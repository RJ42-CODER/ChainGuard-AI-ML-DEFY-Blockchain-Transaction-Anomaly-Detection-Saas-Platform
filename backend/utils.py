#code
import pandas as pd
import joblib
from pathlib import Path
from typing import List

# Base paths
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.joblib"


def load_model(path: Path = MODEL_PATH):
    """
    Load the trained ChainGuard model from disk.
    """
    if not path.exists():
        raise FileNotFoundError(f"Model file not found at {path}")
    return joblib.load(path)


def get_feature_cols(df: pd.DataFrame) -> List[str]:
    """
    Return the list of feature columns (f1..fN) used by the model.
    """
    return [c for c in df.columns if c.startswith("f")]


def predict_for_dataframe(model, df: pd.DataFrame) -> pd.DataFrame:
    """
    Take a dataframe with feature columns f1..fN and
    return a copy with predicted_class and risk_score appended.
    """
    feature_cols = get_feature_cols(df)
    X = df[feature_cols].astype(float)

    proba = model.predict_proba(X)[:, 1]
    pred_class = (proba >= 0.5).astype(int)
    risk_score = (proba * 100).round(2)

    out = df.copy()
    out["predicted_class"] = pred_class  # 1 = fraud, 0 = normal
    out["risk_score"] = risk_score       # 0–100 score
    return out


def predict_for_csv(
    model,
    input_path: str,
    output_path: str = "predictions.csv",
) -> str:
    """
    Load transactions from a CSV, score them, and write predictions to a new CSV.
    Returns the path to the output file.
    """
    df = pd.read_csv(input_path)
    scored_df = predict_for_dataframe(model, df)
    scored_df.to_csv(output_path, index=False)
    return output_path
