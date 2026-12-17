import argparse
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Normalize a labelled email CSV.")
    parser.add_argument("input", help="Input CSV path")
    parser.add_argument("--output", default="dataset/processed/email_corpus.csv")
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    missing = {"label", "message"} - set(frame.columns)
    if missing:
        raise SystemExit("CSV must contain label and message columns.")
    frame = frame[["label", "message"]].dropna()
    frame["label"] = frame["label"].astype(str).str.strip().str.lower()
    frame = frame[frame["label"].isin(["ham", "spam"])]
    frame = frame.drop_duplicates(subset=["message"])

    import os
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame)} records to {args.output}")
    print(frame["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
