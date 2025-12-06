# backend/api.py

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import numpy as np
from io import BytesIO
from web3 import Web3
import hashlib
import hmac
import os
import secrets
import joblib
from pathlib import Path
from dotenv import load_dotenv
import matplotlib

matplotlib.use("Agg")  # Use non-interactive backend
import matplotlib.pyplot as plt  # noqa: E402

from utils import load_model
from blockchain_client import send_alert

# Load environment variables
load_dotenv()

app = FastAPI(
    title="ChainGuard DeFi Risk Scoring API",
    description=(
        "Upload a transactions CSV to get combined (supervised + unsupervised) "
        "risk scores, bands, and optional on-chain alerts."
    ),
    version="3.0.0",
)

# CORS for React frontend (Vite dev server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "*",  # keep during development; restrict in production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent

# Supervised classifier
sup_model = load_model()

# Unsupervised model (optional)
try:
    uf_model_path = BASE_DIR / "unsupervised_iforest.joblib"
    uf_model = joblib.load(uf_model_path)  # IsolationForest
except FileNotFoundError:
    uf_model = None
    print(
        "[WARN] unsupervised_iforest.joblib not found – "
        "API will use only supervised scores."
    )

THRESHOLD = 70.0  # threshold on FINAL risk score for on-chain alerts

# Privacy-preserving configuration
PRIVACY_SALT = os.getenv("PRIVACY_SALT", secrets.token_hex(32))  # 64-char hex salt
ENABLE_PRIVACY_HASHING = os.getenv("ENABLE_PRIVACY_HASHING", "true").lower() == "true"


def safe_checksum(address: str) -> str:
    """Convert to checksum address without breaking rows."""
    try:
        addr_str = str(address).strip()
        if not addr_str or addr_str.lower() == "nan":
            return addr_str
        return Web3.to_checksum_address(addr_str)
    except Exception:
        return str(address).strip()


def hash_with_salt(data: str, salt: str = None) -> str:
    """
    Privacy-preserving hash with salt.
    Uses HMAC-SHA256 for secure hashing with salt.
    """
    if salt is None:
        salt = PRIVACY_SALT

    data_str = str(data).strip().lower()

    hashed = hmac.new(
        salt.encode("utf-8"),
        data_str.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    # Shorten for display
    return hashed[:16]


def hash_wallet(addr: str) -> str:
    """
    Privacy-preserving wallet address hashing with salt.
    Returns a consistent hash for the same address (deterministic).
    """
    if not ENABLE_PRIVACY_HASHING:
        return str(addr)

    try:
        normalized = Web3.to_checksum_address(str(addr).strip())
    except Exception:
        normalized = str(addr).strip().lower()

    return hash_with_salt(normalized)


def hash_transaction_id(tx_id: str) -> str:
    """Privacy-preserving transaction ID hashing with salt."""
    if not ENABLE_PRIVACY_HASHING:
        return str(tx_id)
    return hash_with_salt(str(tx_id))


def classify_band(score: float) -> str:
    """Map final risk score (0–100) to Low / Medium / High band."""
    if score < 50:
        return "Low"
    elif score < 80:
        return "Medium"
    else:
        return "High"


# --------------------------------------------------------------------
# Basic endpoints
# --------------------------------------------------------------------
@app.post("/predict-test")
async def predict_test(file: UploadFile = File(...)):
    """
    Tiny test endpoint: just returns a small JSON list so we can
    confirm the frontend can read it.
    """
    content = await file.read()
    return [
        {
            "message": "ok",
            "filename": file.filename,
            "size_bytes": len(content),
        }
    ]


@app.get("/")
async def root():
    # React runs separately; this just confirms API status
    return {
        "message": "ChainGuard API running. POST a CSV to /predict.",
        "version": app.version,
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    try:
        model_status = "loaded" if sup_model is not None else "not loaded"
        model_features = None
        if sup_model is not None and hasattr(sup_model, "feature_names_in_"):
            model_features = len(sup_model.feature_names_in_)

        return {
            "status": "ok",
            "model": model_status,
            "model_features": model_features,
            "unsupervised_model": "loaded" if uf_model is not None else "not available",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/test-model")
async def test_model():
    """Test endpoint to verify model works with sample data."""
    try:
        if hasattr(sup_model, "feature_names_in_"):
            test_features = list(sup_model.feature_names_in_)
        else:
            test_features = [f"f{i}" for i in range(1, 167)]

        test_data = pd.DataFrame({feat: [0.0] for feat in test_features})
        proba = sup_model.predict_proba(test_data)[:, 1]

        return {
            "status": "success",
            "model_works": True,
            "test_prediction": float(proba[0]),
            "features_used": len(test_features),
        }
    except Exception as e:
        import traceback

        return {
            "status": "error",
            "error": str(e),
            "traceback": traceback.format_exc(),
        }


# --------------------------------------------------------------------
# Main endpoint: combined supervised + unsupervised
# --------------------------------------------------------------------


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    """
    1. Read uploaded CSV (must contain wallet + f1..fN features).
    2. Compute supervised risk score (Random Forest).
    3. Compute unsupervised anomaly risk (IsolationForest) if available.
    4. Combine into final_risk_score.
    5. Trigger on-chain alerts for high-risk rows.
    6. Return records for the dashboard.
    """
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Empty file uploaded.")

        try:
            df = pd.read_csv(BytesIO(contents))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {str(e)}")

        if df.empty:
            raise HTTPException(status_code=400, detail="CSV file is empty.")

        if "wallet" not in df.columns:
            return {"error": "CSV must contain a 'wallet' column."}

        # Wallet processing: keep original, use hashed for UI
        try:
            df["wallet_original"] = df["wallet"].apply(safe_checksum)
            df["wallet"] = df["wallet_original"].apply(hash_wallet)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Error processing wallet addresses: {str(e)}. "
                    "Please ensure wallet column contains valid addresses."
                ),
            )

        # Hash transaction IDs if present
        tx_id_cols = ["tx_id", "txId", "transaction_id", "hash", "tx_hash"]
        for col in tx_id_cols:
            if col in df.columns:
                df[f"{col}_original"] = df[col]
                df[col] = df[col].apply(hash_transaction_id)

        # ---------------- Supervised features ----------------
        if hasattr(sup_model, "feature_names_in_"):
            sup_features = list(sup_model.feature_names_in_)
        else:
            sup_features = [c for c in df.columns if c.startswith("f")]

        if not sup_features:
            return {"error": "No feature columns (f1..fN) found in CSV."}

        X_sup = df.reindex(columns=sup_features, fill_value=0)
        X_sup = X_sup.astype(float)
        X_sup = X_sup.replace([np.inf, -np.inf], np.nan).fillna(0)

        # Supervised prediction
        try:
            proba = sup_model.predict_proba(X_sup)[:, 1]
            risk_sup = (proba * 100).round(2)
            y_pred = (proba >= 0.5).astype(int)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Model prediction failed: {str(e)}. "
                    f"Features shape: {X_sup.shape}, Expected: {len(sup_features)} features."
                ),
            )

        df["predicted_class"] = y_pred
        df["risk_score_supervised"] = risk_sup

        # ---------------- Unsupervised model ----------------
        if uf_model is not None:
            if hasattr(uf_model, "feature_names_in_"):
                uf_features = list(uf_model.feature_names_in_)
            else:
                uf_features = sup_features

            X_unsup = df.reindex(columns=uf_features, fill_value=0)
            raw_scores = uf_model.score_samples(X_unsup)
            anomaly = -raw_scores

            a_min, a_max = float(anomaly.min()), float(anomaly.max())
            if a_max == a_min:
                unsup_scaled = np.full_like(anomaly, 50.0, dtype=float)
            else:
                unsup_scaled = (anomaly - a_min) / (a_max - a_min) * 100.0

            risk_unsup = np.round(unsup_scaled, 2)
            df["risk_score_unsupervised"] = risk_unsup
        else:
            risk_unsup = None
            df["risk_score_unsupervised"] = np.nan

        # ---------------- Combine scores ----------------
        if risk_unsup is not None:
            final_risk = 0.7 * risk_sup + 0.3 * df["risk_score_unsupervised"].values
        else:
            final_risk = risk_sup

        df["final_risk_score"] = np.round(final_risk, 2)
        df["risk_band"] = df["final_risk_score"].apply(classify_band)

        # ---------------- On-chain alerts ----------------
        df["alert_tx_hash"] = None
        df["alert_error"] = None

        for idx, row in df.iterrows():
            score = float(row["final_risk_score"])
            if score < THRESHOLD:
                continue

            wallet = row.get("wallet_original", row["wallet"])
            try:
                tx_hash = send_alert(wallet, score)
                df.at[idx, "alert_tx_hash"] = tx_hash
            except Exception as e:
                df.at[idx, "alert_error"] = str(e)

        # ---------------- Prepare return data ----------------
        columns_to_drop = ["wallet_original"]
        tx_id_cols_original = [
            f"{col}_original" for col in ["tx_id", "txId", "transaction_id", "hash", "tx_hash"]
        ]
        columns_to_drop.extend([col for col in tx_id_cols_original if col in df.columns])

        df_return = df.drop(columns=[c for c in columns_to_drop if c in df.columns])

        if "final_risk_score" in df_return.columns:
            df_return["risk_score"] = df_return["final_risk_score"]

        df_return = df_return.replace({np.nan: None})

        try:
            result = df_return.to_dict(orient="records")
            import json

            json.dumps(result)  # sanity check
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to serialize results: {str(e)}",
            )

        print(f"[SUCCESS] Processed {len(result)} rows successfully")
        return result

    except HTTPException:
        # Re-raise FastAPI HTTPException as-is
        raise
    except Exception as e:
        import traceback

        error_detail = str(e)
        traceback_str = traceback.format_exc()
        print(f"Error in /predict endpoint: {error_detail}")
        print(f"Traceback: {traceback_str}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {error_detail}. Check server logs for details.",
        )


# --------------------------------------------------------------------
# Histogram endpoint
# --------------------------------------------------------------------


@app.post("/histogram")
async def get_histogram(
    file: UploadFile = File(...),
    threshold: float = Query(70.0, ge=0, le=100),
):
    """
    Generate and return a histogram image of risk score distribution.
    Uses the same ML models as /predict endpoint.
    """
    try:
        contents = await file.read()
        df = pd.read_csv(BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV file: {str(e)}")

    if "wallet" not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="CSV must contain a 'wallet' column.",
        )

    if hasattr(sup_model, "feature_names_in_"):
        sup_features = list(sup_model.feature_names_in_)
    else:
        sup_features = [c for c in df.columns if c.startswith("f")]

    if not sup_features:
        raise HTTPException(
            status_code=400,
            detail="No feature columns (f1..fN) found in CSV.",
        )

    X_sup = df.reindex(columns=sup_features, fill_value=0)

    try:
        proba = sup_model.predict_proba(X_sup)[:, 1]
        risk_sup = (proba * 100).round(2)

        if uf_model is not None:
            if hasattr(uf_model, "feature_names_in_"):
                uf_features = list(uf_model.feature_names_in_)
            else:
                uf_features = sup_features

            X_unsup = df.reindex(columns=uf_features, fill_value=0)
            raw_scores = uf_model.score_samples(X_unsup)
            anomaly = -raw_scores

            a_min, a_max = float(anomaly.min()), float(anomaly.max())
            if a_max == a_min:
                unsup_scaled = np.full_like(anomaly, 50.0, dtype=float)
            else:
                unsup_scaled = (anomaly - a_min) / (a_max - a_min) * 100.0

            risk_unsup = np.round(unsup_scaled, 2)
            risk_scores = (0.7 * risk_sup + 0.3 * risk_unsup).round(2)
        else:
            risk_scores = risk_sup

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Model prediction failed: {str(e)}",
        )

    try:
        fig, ax = plt.subplots(figsize=(10, 6), facecolor="#0f172a")
        ax.set_facecolor("#0f172a")

        bins = np.linspace(0, 100, 21)
        n, bins, patches = ax.hist(
            risk_scores,
            bins=bins,
            edgecolor="#1e293b",
            linewidth=1.5,
            alpha=0.8,
        )

        for i, (patch, count) in enumerate(zip(patches, n)):
            bin_center = (bins[i] + bins[i + 1]) / 2
            if bin_center >= threshold:
                patch.set_facecolor("#ef4444")  # High
            elif bin_center >= 50:
                patch.set_facecolor("#fbbf24")  # Medium
            else:
                patch.set_facecolor("#22c55e")  # Low

        ax.set_xlabel("Risk Score", color="#cbd5e1", fontsize=12, fontweight="bold")
        ax.set_ylabel(
            "Number of Transactions", color="#cbd5e1", fontsize=12, fontweight="bold"
        )
        ax.set_title(
            "Risk Score Distribution",
            color="#e2e8f0",
            fontsize=14,
            fontweight="bold",
            pad=20,
        )

        ax.axvline(
            x=threshold,
            color="#60a5fa",
            linestyle="--",
            linewidth=2,
            label=f"Alert Threshold ({threshold})",
        )
        ax.legend(
            loc="upper right",
            facecolor="#1e293b",
            edgecolor="#334155",
            labelcolor="#cbd5e1",
        )

        ax.tick_params(colors="#94a3b8", labelsize=10)
        for spine in ax.spines.values():
            spine.set_color("#334155")
        ax.grid(True, alpha=0.1, color="#334155", linestyle="-", linewidth=0.5)

        high_risk_count = (risk_scores >= threshold).sum()
        stats_text = (
            f"Total: {len(risk_scores)} | High Risk (≥{threshold}): {high_risk_count}"
        )
        ax.text(
            0.5,
            0.98,
            stats_text,
            transform=ax.transAxes,
            fontsize=10,
            color="#94a3b8",
            ha="center",
            va="top",
            bbox=dict(
                boxstyle="round",
                facecolor="#1e293b",
                alpha=0.8,
                edgecolor="#334155",
            ),
        )

        plt.tight_layout()

        img_buffer = BytesIO()
        plt.savefig(
            img_buffer,
            format="png",
            dpi=100,
            bbox_inches="tight",
            facecolor="#0f172a",
            edgecolor="none",
        )
        img_buffer.seek(0)
        plt.close(fig)

        return StreamingResponse(img_buffer, media_type="image/png")
    except Exception as e:
        plt.close("all")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate histogram: {str(e)}",
        )
