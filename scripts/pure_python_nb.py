import csv
import io
import json
import math
import random
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = PROJECT_ROOT / "dataset" / "spam.csv"
DEFAULT_MODEL = PROJECT_ROOT / "model" / "pure_python_nb.json"
CLASSES = ("ham", "spam")
URL_PATTERN = re.compile(r"http[s]?://\S+", re.IGNORECASE)
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text):
    value = "" if text is None else str(text)
    value = URL_PATTERN.sub(" urltoken ", value.lower())
    return TOKEN_PATTERN.findall(value)


def read_dataset(path):
    records = []
    seen = {}
    original_rows = 0
    dataset_path = Path(path)

    try:
        content = dataset_path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        content = dataset_path.read_text(encoding="latin-1")
    reader = csv.reader(io.StringIO(content, newline=""))
    header = next(reader, None)
    if not header:
        raise ValueError("Training CSV is empty.")

    columns = [column.strip().lower() for column in header]
    if "label" in columns and "message" in columns:
        label_index, message_index = columns.index("label"), columns.index("message")
    elif "v1" in columns and "v2" in columns:
        label_index, message_index = columns.index("v1"), columns.index("v2")
    else:
        raise ValueError(
            "Training CSV must contain label/message or v1/v2 columns."
        )

    for row in reader:
        original_rows += 1
        if max(label_index, message_index) >= len(row):
            continue
        label = row[label_index].strip().lower()
        message = row[message_index].strip()
        normalized_message = " ".join(tokenize(message))
        if label not in CLASSES or not normalized_message:
            continue
        if normalized_message in seen:
            if seen[normalized_message] != label:
                raise ValueError("A message has conflicting ham and spam labels.")
            continue
        seen[normalized_message] = label
        records.append((normalized_message, label))

    counts = Counter(label for _, label in records)
    if any(counts[label] < 2 for label in CLASSES):
        raise ValueError("Training CSV must have at least two unique messages per class.")
    return records, original_rows


def stratified_split(records, test_size=0.2, seed=42):
    if not 0 < test_size < 1:
        raise ValueError("test_size must be greater than 0 and less than 1.")

    rng = random.Random(seed)
    training = []
    testing = []
    for label in CLASSES:
        examples = [record for record in records if record[1] == label]
        if len(examples) < 2:
            raise ValueError("Each class needs at least two messages for a train/test split.")
        rng.shuffle(examples)
        test_count = max(1, min(len(examples) - 1, round(len(examples) * test_size)))
        testing.extend(examples[:test_count])
        training.extend(examples[test_count:])

    rng.shuffle(training)
    rng.shuffle(testing)
    return training, testing


class PurePythonMultinomialNB:
    def __init__(
        self,
        alpha,
        class_document_counts,
        token_counts,
        vocabulary,
        metadata=None,
    ):
        self.alpha = float(alpha)
        self.class_document_counts = Counter(class_document_counts)
        self.token_counts = {
            label: Counter(token_counts[label])
            for label in CLASSES
        }
        self.vocabulary = frozenset(vocabulary)
        self.class_token_totals = {
            label: sum(self.token_counts[label].values())
            for label in CLASSES
        }
        self.metadata = metadata or {}

    @classmethod
    def fit(cls, messages, labels, alpha=1.0):
        if not math.isfinite(alpha) or alpha <= 0:
            raise ValueError("Laplace smoothing alpha must be a positive finite number.")
        if len(messages) != len(labels) or not messages:
            raise ValueError("Training messages and labels must be non-empty and aligned.")

        document_counts = Counter()
        token_counts = {label: Counter() for label in CLASSES}
        vocabulary = set()
        for message, label in zip(messages, labels):
            if label not in CLASSES:
                raise ValueError("Labels must be ham or spam.")
            document_counts[label] += 1
            tokens = tokenize(message)
            token_counts[label].update(tokens)
            vocabulary.update(tokens)

        if any(document_counts[label] == 0 for label in CLASSES):
            raise ValueError("Training data must contain both ham and spam messages.")
        if not vocabulary:
            raise ValueError("Training messages contain no usable words.")
        return cls(alpha, document_counts, token_counts, vocabulary)

    def _log_scores(self, message):
        total_documents = sum(self.class_document_counts.values())
        message_tokens = Counter(tokenize(message))
        scores = {}
        for label in CLASSES:
            score = math.log(self.class_document_counts[label] / total_documents)
            denominator = self.class_token_totals[label] + self.alpha * len(self.vocabulary)
            for token, count in message_tokens.items():
                if token in self.vocabulary:
                    numerator = self.token_counts[label][token] + self.alpha
                    score += count * math.log(numerator / denominator)
            scores[label] = score
        return scores

    def predict_proba(self, message):
        scores = self._log_scores(message)
        maximum = max(scores.values())
        exponentials = {label: math.exp(score - maximum) for label, score in scores.items()}
        normalizer = sum(exponentials.values())
        return {label: exponentials[label] / normalizer for label in CLASSES}

    def predict(self, message):
        scores = self._log_scores(message)
        return max(CLASSES, key=lambda label: scores[label])

    def explain(self, message, label, limit=8):
        label = str(label).lower()
        if label not in CLASSES:
            return []
        token_counts = Counter(token for token in tokenize(message) if token in self.vocabulary)
        if not token_counts:
            return []

        totals = {
            class_name: self.class_token_totals[class_name]
            + self.alpha * len(self.vocabulary)
            for class_name in CLASSES
        }
        contributions = []
        for token, count in token_counts.items():
            spam_log_probability = math.log(
                (self.token_counts["spam"][token] + self.alpha) / totals["spam"]
            )
            ham_log_probability = math.log(
                (self.token_counts["ham"][token] + self.alpha) / totals["ham"]
            )
            contribution = spam_log_probability - ham_log_probability
            if label == "ham":
                contribution *= -1
            if contribution > 0:
                contributions.append((contribution * count, token))
        contributions.sort(reverse=True)
        return [token for _, token in contributions[:limit]]

    def to_dict(self):
        return {
            "format_version": 1,
            "algorithm": "multinomial_naive_bayes",
            "alpha": self.alpha,
            "classes": list(CLASSES),
            "class_document_counts": dict(self.class_document_counts),
            "token_counts": {
                label: dict(self.token_counts[label])
                for label in CLASSES
            },
            "vocabulary": sorted(self.vocabulary),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data):
        if data.get("format_version") != 1:
            raise ValueError("Unsupported pure-Python model format.")
        if data.get("algorithm") != "multinomial_naive_bayes":
            raise ValueError("Unsupported pure-Python model algorithm.")
        if data.get("classes") != list(CLASSES):
            raise ValueError("Pure-Python model must contain ham and spam classes.")
        document_counts = data.get("class_document_counts")
        token_counts = data.get("token_counts")
        vocabulary = data.get("vocabulary")
        metadata = data.get("metadata", {})
        if (
            not isinstance(document_counts, dict)
            or set(document_counts) != set(CLASSES)
            or not isinstance(token_counts, dict)
            or set(token_counts) != set(CLASSES)
            or not isinstance(vocabulary, list)
            or not vocabulary
            or any(not isinstance(token, str) for token in vocabulary)
            or not isinstance(metadata, dict)
        ):
            raise ValueError("Pure-Python model contains invalid serialized fields.")
        if any(
            type(count) is not int or count <= 0
            for count in document_counts.values()
        ):
            raise ValueError("Pure-Python model contains invalid document counts.")
        if any(
            not isinstance(token_counts[label], dict)
            or any(
                type(count) is not int or count < 0
                for count in token_counts[label].values()
            )
            or not set(token_counts[label]).issubset(vocabulary)
            for label in CLASSES
        ):
            raise ValueError("Pure-Python model contains invalid token counts.")
        model = cls(
            alpha=data["alpha"],
            class_document_counts=document_counts,
            token_counts=token_counts,
            vocabulary=vocabulary,
            metadata=metadata,
        )
        if (
            not math.isfinite(model.alpha)
            or model.alpha <= 0
            or not model.vocabulary
            or any(model.class_document_counts[label] <= 0 for label in CLASSES)
        ):
            raise ValueError("Pure-Python model contains invalid training data.")
        if any(
            not isinstance(count, int) or count < 0
            for label in CLASSES
            for count in model.token_counts[label].values()
        ):
            raise ValueError("Pure-Python model contains invalid token counts.")
        return model


def _class_metrics(true_labels, predicted_labels, label):
    true_positive = sum(
        actual == label and predicted == label
        for actual, predicted in zip(true_labels, predicted_labels)
    )
    false_positive = sum(
        actual != label and predicted == label
        for actual, predicted in zip(true_labels, predicted_labels)
    )
    false_negative = sum(
        actual == label and predicted != label
        for actual, predicted in zip(true_labels, predicted_labels)
    )
    support = sum(actual == label for actual in true_labels)
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / support if support else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1-score": f1,
        "support": support,
    }


def _average_precision(labels, spam_probabilities):
    positive_count = sum(label == "spam" for label in labels)
    if not positive_count:
        return 0.0

    ranked = sorted(zip(spam_probabilities, labels), reverse=True)
    true_positive = false_positive = 0
    previous_recall = average_precision = 0.0
    index = 0
    while index < len(ranked):
        score = ranked[index][0]
        end = index
        while end < len(ranked) and ranked[end][0] == score:
            if ranked[end][1] == "spam":
                true_positive += 1
            else:
                false_positive += 1
            end += 1
        recall = true_positive / positive_count
        precision = true_positive / (true_positive + false_positive)
        average_precision += (recall - previous_recall) * precision
        previous_recall = recall
        index = end
    return average_precision


def evaluate(model, records):
    true_labels = [label for _, label in records]
    predicted_labels = [model.predict(message) for message, _ in records]
    probabilities = [model.predict_proba(message)["spam"] for message, _ in records]
    class_report = {
        label: _class_metrics(true_labels, predicted_labels, label)
        for label in CLASSES
    }
    accuracy = sum(
        actual == predicted
        for actual, predicted in zip(true_labels, predicted_labels)
    ) / len(records)
    macro_f1 = sum(class_report[label]["f1-score"] for label in CLASSES) / len(CLASSES)
    confusion = [
        [
            sum(actual == actual_label and predicted == predicted_label
                for actual, predicted in zip(true_labels, predicted_labels))
            for predicted_label in CLASSES
        ]
        for actual_label in CLASSES
    ]
    return {
        "accuracy": accuracy,
        "precision": class_report["spam"]["precision"],
        "recall": class_report["spam"]["recall"],
        "f1": class_report["spam"]["f1-score"],
        "macro_f1": macro_f1,
        "pr_auc": _average_precision(true_labels, probabilities),
        "confusion_matrix": {
            "labels": list(CLASSES),
            "values": confusion,
        },
        "classification_report": class_report,
    }


def train_and_save(dataset_path=DEFAULT_DATASET, model_path=DEFAULT_MODEL, test_size=0.2, seed=42):
    records, original_rows = read_dataset(dataset_path)
    training_records, test_records = stratified_split(records, test_size=test_size, seed=seed)
    model = PurePythonMultinomialNB.fit(
        [message for message, _ in training_records],
        [label for _, label in training_records],
        alpha=1.0,
    )
    results = evaluate(model, test_records)
    class_distribution = dict(Counter(label for _, label in records))
    important_features = []
    vocabulary_size = len(model.vocabulary)
    denominators = {
        label: model.class_token_totals[label] + model.alpha * vocabulary_size
        for label in CLASSES
    }
    for token in model.vocabulary:
        spam_score = math.log(
            (model.token_counts["spam"][token] + model.alpha) / denominators["spam"]
        ) - math.log(
            (model.token_counts["ham"][token] + model.alpha) / denominators["ham"]
        )
        if spam_score > 0:
            important_features.append({"feature": token, "score": spam_score})
    important_features.sort(key=lambda item: item["score"], reverse=True)

    training_date = datetime.now(timezone.utc).isoformat()
    metadata = {
        "model_version": "mailguard-pure-python-nb-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S"),
        "active_model": "pure-python-multinomial-naive-bayes",
        "selected_model": "Pure-Python Multinomial Naive Bayes",
        "algorithm": "Multinomial Naive Bayes with Laplace smoothing",
        "training_date": training_date,
        "probability_calibrated": False,
        "dataset": {
            "name": Path(dataset_path).name,
            "is_sms": Path(dataset_path).name.lower() == "spam.csv",
            "original_rows": original_rows,
            "processed_rows": len(records),
            "removed_rows": original_rows - len(records),
            "class_distribution": class_distribution,
            "training_samples": len(training_records),
            "test_samples": len(test_records),
            "feature_count": vocabulary_size,
        },
        "training_configuration": {
            "test_size": test_size,
            "random_seed": seed,
            "laplace_alpha": model.alpha,
            "vocabulary_fit_on": "training split only",
        },
        "validation_comparison": {},
        "test_metrics": {
            key: value for key, value in results.items()
            if key not in ("confusion_matrix", "classification_report")
        },
        "confusion_matrix": results["confusion_matrix"],
        "classification_report": results["classification_report"],
        "important_spam_features": important_features[:20],
    }
    model.metadata = metadata
    output_path = Path(model_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as handle:
        json.dump(model.to_dict(), handle, ensure_ascii=True, indent=2)
    temporary_path.replace(output_path)
    return metadata


def load_model(path=DEFAULT_MODEL):
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Pure-Python model file must contain a JSON object.")
    return PurePythonMultinomialNB.from_dict(data)
