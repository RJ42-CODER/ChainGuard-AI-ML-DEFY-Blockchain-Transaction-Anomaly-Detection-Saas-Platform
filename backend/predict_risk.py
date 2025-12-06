# backend/predict_risk.py

import sys
import pandas as pd
import joblib
from pathlib import Path

from blockchain_client import send_alert

THRESHOLD = 70.0  # risk_score threshold for on-chain alert

# Base directory
BASE_DIR = Path(__file__).resolve().parent

# 1. Load trained model
model_path = BASE_DIR / "model.joblib"
model = joblib.load(model_path)

# 2. Read input file path (default: new_transactions.csv)
if len(sys.argv) > 1:
    input_path = Path(sys.argv[1])
else:
    input_path = BASE_DIR / "new_transactions.csv"

df = pd.read_csv(input_path)

# 3. Features must have same columns f1..fN as in training
feature_cols = [c for c in df.columns if c.startswith("f")]

# 4. Predict probabilities, classes, and risk score
proba = model.predict_proba(df[feature_cols])[:, 1]
pred_class = (proba >= 0.5).astype(int)         # 1 = fraud, 0 = normal
risk_score = (proba * 100).round(2)             # 0–100 scale

# 5. Attach predictions to dataframe
df["predicted_class"] = pred_class
df["risk_score"] = risk_score
df["alert_tx_hash"] = None  # to store blockchain transaction hashes

# 6. Send alerts for high-risk rows
for idx, row in df.iterrows():
    wallet = row.get("wallet")
    score = float(row["risk_score"])

    if not isinstance(wallet, str):
        continue
    if score < THRESHOLD:
        continue

    try:
        tx_hash = send_alert(wallet, score)
        print(f"Alert sent for {wallet} (score={score}) -> tx {tx_hash}")
        df.at[idx, "alert_tx_hash"] = tx_hash
    except Exception as e:
        print(f"Failed to send alert for {wallet}: {e}")

# 7. Save to output file
output_path = BASE_DIR / "predictions.csv"
df.to_csv(output_path, index=False)
print(f"Saved predictions (and any tx hashes) to {output_path}")
