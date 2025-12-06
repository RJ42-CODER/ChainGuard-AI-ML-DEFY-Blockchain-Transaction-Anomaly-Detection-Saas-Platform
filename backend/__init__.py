"""
ChainGuard Backend Package
DeFi Transaction Risk Scoring API
"""

__version__ = "3.0.0"

# Export main functions for easier imports
from .utils import load_model, predict_for_csv, predict_for_dataframe, get_feature_cols
from .blockchain_client import send_alert

__all__ = [
    "load_model",
    "predict_for_csv",
    "predict_for_dataframe",
    "get_feature_cols",
    "send_alert",
]

