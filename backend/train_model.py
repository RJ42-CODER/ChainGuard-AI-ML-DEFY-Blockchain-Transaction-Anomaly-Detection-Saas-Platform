# backend/train_model.py

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score
import joblib
from pathlib import Path
import numpy as np

# ---------------- 0. Helpers ----------------

def classify_band(score: float) -> str:
    """Map final risk score (0–100) to Low / Medium / High band."""
    if score < 50:
        return "Low"
    elif score < 80:
        return "Medium"
    else:
        return "High"


# ---------------- 1. Load datasets ----------------
BASE_DIR = Path(__file__).resolve().parent
BASE_PATH = BASE_DIR.parent / "dataset" / "elliptic_bitcoin_dataset"

# Edgelist (not used yet, but loaded for possible future graph features)
df_edges = pd.read_csv(BASE_PATH / "elliptic_txs_edgelist.csv", header=None)
df_edges.columns = ["txId1", "txId2"]

# Labels: txId + class (0,1,2 or 'unknown')
df_labels = pd.read_csv(BASE_PATH / "elliptic_txs_classes.csv")
df_labels.columns = ["txId", "class"]

# Features: no header in file → create our own
df_features = pd.read_csv(BASE_PATH / "elliptic_txs_features.csv", header=None)
n_cols = df_features.shape[1]
# columns: txId, time_step, f1..fN
df_features.columns = ["txId"] + [f"f{i}" for i in range(1, n_cols)]

# Merge features + labels
df = df_features.merge(df_labels, on="txId", how="left")
print("Merged dataset shape:", df.shape)
print(df.head())
print("Features columns:", df_features.columns[:10])
print("Labels columns:", df_labels.columns)

# ---------------- 2. Prepare labeled data (drop 'unknown') ----------------
df_train = df[df["class"] != "unknown"].copy()

# Convert to integer and create binary fraud label
df_train["class_int"] = df_train["class"].astype(int)
y = (df_train["class_int"] == 2).astype(int)   # 1 = fraud/illicit, 0 = normal/lic it

# Feature columns are all f1..fN (no txId, no class)
feature_cols = [c for c in df.columns if c.startswith("f")]
X = df_train[feature_cols].astype(float)

print("Training rows:", X.shape[0])

# ---------------- 3. Train/test split ----------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ---------------- 4. Train supervised model ----------------
model = RandomForestClassifier(
    n_estimators=300,
    n_jobs=-1,
    class_weight="balanced",
    random_state=42,
)
model.fit(X_train, y_train)

# ---------------- 5. Evaluate on labeled test set ----------------
y_pred = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

print("Classification report (on labeled test set):")
print(classification_report(y_test, y_pred))

roc = roc_auc_score(y_test, y_proba)
print("ROC-AUC:", roc)

# ---------------- 6. Save supervised model ----------------
model.feature_names_in_ = feature_cols  # ensure feature names are stored
model_path = BASE_DIR / "model.joblib"
joblib.dump(model, model_path)
print(f"Saved model to {model_path}")

# ---------------- 7. Risk report (supervised + unsupervised + combined) ----

# 7.1 Supervised scores for ALL transactions (including 'unknown')
X_all = df[feature_cols].astype(float)
tx_all = df["txId"]
class_all = df["class"]

proba_all = model.predict_proba(X_all)[:, 1]
risk_sup = (proba_all * 100).round(2)  # 0–100 supervised risk

# 7.2 Unsupervised scores (IsolationForest), if model exists
uf_path = BASE_DIR / "unsupervised_iforest.joblib"
if uf_path.exists():
    print(f"[INFO] Loading unsupervised model from {uf_path}")
    uf_model = joblib.load(uf_path)

    # Align features to unsupervised model if it stored names
    if hasattr(uf_model, "feature_names_in_"):
        uf_features = list(uf_model.feature_names_in_)
    else:
        uf_features = feature_cols

    X_unsup = df.reindex(columns=uf_features, fill_value=0).astype(float)

    # score_samples: higher = more normal → we invert for "risk"
    raw_scores = uf_model.score_samples(X_unsup)
    anomaly = -raw_scores

    a_min, a_max = float(anomaly.min()), float(anomaly.max())
    if a_max == a_min:
        unsup_scaled = np.full_like(anomaly, 50.0, dtype=float)
    else:
        unsup_scaled = (anomaly - a_min) / (a_max - a_min) * 100.0

    risk_unsup = np.round(unsup_scaled, 2)
else:
    print("[WARN] unsupervised_iforest.joblib not found – report will use only supervised scores.")
    uf_model = None
    risk_unsup = np.full_like(risk_sup, np.nan, dtype=float)

# 7.3 Combined final risk
if uf_model is not None:
    final_risk = 0.7 * risk_sup + 0.3 * risk_unsup
else:
    final_risk = risk_sup

final_risk = np.round(final_risk, 2)

# 7.4 Risk band
risk_band = [classify_band(s) for s in final_risk]

# 7.5 Build report DataFrame
report = pd.DataFrame(
    {
        "txId": tx_all,
        "class": class_all,
        "risk_score_supervised": risk_sup,
        "risk_score_unsupervised": risk_unsup,
        "final_risk_score": final_risk,
        "risk_band": risk_band,
    }
).sort_values("final_risk_score", ascending=False)

# Save top N riskiest transactions
top_n = 100
report_path = BASE_DIR / "risk_report_combined.csv"
report.head(top_n).to_csv(report_path, index=False)
print(f"Saved top {top_n} riskiest transactions (combined) to {report_path}")
