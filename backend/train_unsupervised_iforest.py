# backend/train_unsupervised_iforest.py

import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import IsolationForest

from utils import load_model

BASE_DIR = Path(__file__).resolve().parent

def main():
    # Load supervised model to know how many features
    sup_model = load_model()

    if not hasattr(sup_model, "feature_names_in_"):
        raise RuntimeError(
            "Supervised model has no feature_names_in_. "
            "It must be trained on a DataFrame with named columns."
        )

    feature_names = list(sup_model.feature_names_in_)
    n_features = len(feature_names)
    print(f"[INFO] Supervised model uses {n_features} features.")
    print(f"[INFO] First 5 feature names: {feature_names[:5]}")

    # ---- Load Elliptic feature CSV (NO HEADER) ----
    data_path = (
        BASE_DIR
        / ".."
        / "dataset"
        / "elliptic_bitcoin_dataset"
        / "elliptic_txs_features.csv"
    )
    print(f"[INFO] Loading data from: {data_path}")

    # header=None => pandas will assign integer column indices
    df = pd.read_csv(data_path, header=None)
    print(f"[INFO] Raw data shape: {df.shape}")

    total_cols = df.shape[1]

    # We expect: txId + (optional) time_step + n_features
    if total_cols == n_features + 2:
        # txId, time_step, f1..fN
        cols = ["txId", "time_step"] + feature_names
    elif total_cols == n_features + 1:
        # txId, f1..fN
        cols = ["txId"] + feature_names
    else:
        raise RuntimeError(
            f"Unexpected number of columns in {data_path}.\n"
            f"Got {total_cols}, expected {n_features+1} or {n_features+2}.\n"
            "Check the file format."
        )

    df.columns = cols
    print(f"[INFO] Assigned column names. Example: {df.columns[:8].tolist()}")

    # ---- Build feature matrix in SAME ORDER as supervised model ----
    X = df[feature_names].astype(float).fillna(0.0)
    print(f"[INFO] Training IsolationForest on shape: {X.shape}")

    # ---- Train IsolationForest ----
    iforest = IsolationForest(
        n_estimators=200,
        contamination=0.05,
        random_state=42,
        n_jobs=-1,
    )
    iforest.fit(X)

    # Store feature names for API to re-use
    iforest.feature_names_in_ = feature_names

    out_path = BASE_DIR / "unsupervised_iforest.joblib"
    joblib.dump(iforest, out_path)
    print(f"[SUCCESS] Saved unsupervised model to: {out_path}")

if __name__ == "__main__":
    main()
