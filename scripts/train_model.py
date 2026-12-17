import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    average_precision_score, confusion_matrix, classification_report,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC


RANDOM_STATE = 42
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def preprocess_text(text):
    text = "" if pd.isna(text) else str(text)
    text = text.lower()
    text = re.sub(r"http[s]?://\S+", " urltoken ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_sms(path):
    frame = pd.read_csv(path, encoding="latin-1")
    if "v1" not in frame.columns or "v2" not in frame.columns:
        raise ValueError("SMS CSV must contain v1 (label) and v2 (message) columns.")
    frame = frame[["v1", "v2"]].rename(columns={"v1": "label", "v2": "message"})
    frame = frame.dropna(subset=["label", "message"])
    frame["label"] = frame["label"].str.strip().str.lower()
    frame = frame[frame["label"].isin(["ham", "spam"])]
    frame = frame.drop_duplicates(subset=["message"])
    frame["message"] = frame["message"].map(preprocess_text)
    return frame


def load_generic_csv(path):
    frame = pd.read_csv(path)
    if "message" not in frame.columns or "label" not in frame.columns:
        raise ValueError("Email CSV must contain message and label columns.")
    frame = frame[["label", "message"]].dropna(subset=["label", "message"])
    frame["label"] = frame["label"].str.strip().str.lower()
    frame = frame[frame["label"].isin(["ham", "spam"])]
    frame = frame.drop_duplicates(subset=["message"])
    frame["message"] = frame["message"].map(preprocess_text)
    return frame


def metrics(y_true, y_pred):
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, pos_label="spam", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, pos_label="spam", zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, pos_label="spam", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
    }


def main():
    supplied_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("dataset") / "spam.csv"
    sms_path = supplied_path if supplied_path.is_absolute() else Path.cwd() / supplied_path
    if not sms_path.exists() and not supplied_path.is_absolute():
        sms_path = PROJECT_ROOT / supplied_path

    raw_headers = pd.read_csv(sms_path, encoding="latin-1", nrows=0).columns
    is_sms_dataset = {"v1", "v2"}.issubset(raw_headers)
    raw_frame = pd.read_csv(sms_path, encoding="latin-1" if is_sms_dataset else "utf-8-sig")
    original_rows = len(raw_frame)
    frame = load_sms(sms_path) if is_sms_dataset else load_generic_csv(sms_path)
    if frame["label"].nunique() != 2:
        raise ValueError("Training data must contain both ham and spam records.")

    X = frame["message"]
    y = frame["label"]
    X_train_val, X_test, y_train_val, y_test = train_test_split(
        X, y, test_size=0.20, random_state=RANDOM_STATE, stratify=y
    )
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train_val, y_train_val, test_size=0.25, random_state=RANDOM_STATE, stratify=y_train_val
    )

    candidates = {
        "Multinomial Naive Bayes": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=30000, sublinear_tf=True)),
            ("classifier", MultinomialNB()),
        ]),
        "Logistic Regression": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=30000, sublinear_tf=True)),
            ("classifier", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE)),
        ]),
        "Linear SVM": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=30000, sublinear_tf=True)),
            ("classifier", LinearSVC(class_weight="balanced", random_state=RANDOM_STATE)),
        ]),
    }

    comparisons = {}
    trained = {}
    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_validation)
        result = metrics(y_validation, predictions)
        if hasattr(pipeline, "predict_proba"):
            spam_index = list(pipeline.classes_).index("spam")
            result["pr_auc"] = float(average_precision_score(
                (y_validation == "spam").astype(int),
                pipeline.predict_proba(X_validation)[:, spam_index],
            ))
        else:
            decision = pipeline.decision_function(X_validation)
            result["pr_auc"] = float(average_precision_score((y_validation == "spam").astype(int), decision))
        comparisons[name] = result
        trained[name] = pipeline

    selected_name = max(comparisons, key=lambda name: (
        comparisons[name]["f1"], comparisons[name]["recall"], comparisons[name]["precision"]
    ))
    selected = trained[selected_name]
    test_predictions = selected.predict(X_test)
    test_metrics = metrics(y_test, test_predictions)
    if hasattr(selected, "predict_proba"):
        spam_index = list(selected.classes_).index("spam")
        test_scores = selected.predict_proba(X_test)[:, spam_index]
    else:
        test_scores = selected.decision_function(X_test)
    test_metrics["pr_auc"] = float(
        average_precision_score((y_test == "spam").astype(int), test_scores)
    )
    matrix = confusion_matrix(y_test, test_predictions, labels=["ham", "spam"]).tolist()

    model_dir = PROJECT_ROOT / "model"
    model_dir.mkdir(exist_ok=True)
    joblib.dump(selected, model_dir / "spam_classifier.pkl")
    joblib.dump(selected.named_steps["tfidf"], model_dir / "tfidf_vectorizer.pkl")

    vectorizer = selected.named_steps["tfidf"]
    classifier = selected.named_steps["classifier"]
    top_features = []
    if hasattr(classifier, "coef_"):
        names = vectorizer.get_feature_names_out()
        scores = classifier.coef_[0]
        for index in np.argsort(scores)[-20:][::-1]:
            top_features.append({"feature": str(names[index]), "score": float(scores[index])})
    elif hasattr(classifier, "feature_log_prob_"):
        names = vectorizer.get_feature_names_out()
        spam_index = list(classifier.classes_).index("spam")
        ham_index = list(classifier.classes_).index("ham")
        scores = classifier.feature_log_prob_[spam_index] - classifier.feature_log_prob_[ham_index]
        for index in np.argsort(scores)[-20:][::-1]:
            top_features.append({"feature": str(names[index]), "score": float(scores[index])})

    metadata = {
        "model_version": f"mailguard-{datetime.now(timezone.utc):%Y%m%d}-{uuid.uuid4().hex[:8]}",
        "selected_model": selected_name,
        "training_date": datetime.now(timezone.utc).isoformat(),
        "probability_calibrated": False,
        "dataset": {
            "name": "UCI SMS Spam Collection" if is_sms_dataset else sms_path.name,
            "source": (
                "https://archive.ics.uci.edu/dataset/228/sms+spam+collection"
                if is_sms_dataset else None
            ),
            "is_sms": is_sms_dataset,
            "original_rows": int(original_rows),
            "processed_rows": int(len(frame)),
            "removed_rows": int(original_rows - len(frame)),
            "class_distribution": frame["label"].value_counts().to_dict(),
            "training_samples": int(len(X_train)),
            "validation_samples": int(len(X_validation)),
            "test_samples": int(len(X_test)),
            "feature_count": int(len(vectorizer.get_feature_names_out())),
        },
        "validation_comparison": comparisons,
        "test_metrics": test_metrics,
        "confusion_matrix": {
            "labels": ["ham", "spam"],
            "values": matrix,
        },
        "classification_report": classification_report(y_test, test_predictions, output_dict=True),
        "important_spam_features": top_features,
    }
    with open(model_dir / "metadata.json", "w", encoding="utf-8") as handle:
        json.dump(metadata, handle, indent=2)

    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
