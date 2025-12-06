#code# backend/main.py

import argparse
from pathlib import Path

from utils import load_model, predict_for_csv


def main():
    parser = argparse.ArgumentParser(
        description="ChainGuard - DeFi transaction risk scoring CLI"
    )
    parser.add_argument(
        "-i",
        "--input",
        default="new_transactions.csv",
        help="Path to CSV file containing new transactions (default: new_transactions.csv)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="predictions.csv",
        help="Path to CSV file to write predictions (default: predictions.csv)",
    )

    args = parser.parse_args()

    model = load_model()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    out = predict_for_csv(model, str(input_path), str(output_path))
    print(f"[ChainGuard] Saved predictions to {out}")


if __name__ == "__main__":
    main()
