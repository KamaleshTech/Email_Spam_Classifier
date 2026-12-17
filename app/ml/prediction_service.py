import json
import logging
import os
import re
from email import policy
from email.utils import parseaddr
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlparse

from scripts.pure_python_nb import load_model as load_pure_python_model


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(os.environ.get("MODEL_DIR", PROJECT_ROOT / "model"))
MODEL_PATH = MODEL_DIR / "spam_classifier.pkl"
FALLBACK_MODEL_PATH = MODEL_DIR / "pure_python_nb.json"
METADATA_PATH = MODEL_DIR / "metadata.json"
PURE_PYTHON_MODEL_NAME = "pure-python-multinomial-naive-bayes"
logger = logging.getLogger(__name__)


def preprocess_text(text):
    text = "" if text is None else str(text)
    text = text.lower()
    text = re.sub(r"http[s]?://\S+", " urltoken ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class PredictionService:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.metadata = {}
        self.load_error = None
        self.active_model = None
        self.status_message = None
        self._loaded = False

    def load(self):
        if self._loaded:
            return
        self._loaded = True
        prefer_sklearn = os.environ.get("MAILGUARD_PREFER_SKLEARN", "").lower() in {
            "1", "true", "yes",
        }
        self._prefer_sklearn = prefer_sklearn
        if prefer_sklearn:
            self._load_sklearn_model()
        if self.model is None:
            self._load_fallback_model()
        if self.model is None and not prefer_sklearn:
            self._load_sklearn_model()
        if self.model is None:
            self.load_error = (
                "No usable model is available. Train the pure-Python fallback with "
                "python scripts/train_pure_python_model.py."
            )
            logger.error("%s", self.load_error)

    def _load_sklearn_model(self):
        if not MODEL_PATH.exists():
            return False
        try:
            import joblib

            model = joblib.load(MODEL_PATH)
            vectorizer = None
            vectorizer_path = MODEL_DIR / "tfidf_vectorizer.pkl"
            if not hasattr(model, "named_steps") and vectorizer_path.exists():
                vectorizer = joblib.load(vectorizer_path)
            metadata = {}
            if METADATA_PATH.exists():
                with METADATA_PATH.open("r", encoding="utf-8") as handle:
                    metadata = json.load(handle)
            self.model = model
            self.vectorizer = vectorizer
            self.metadata = metadata
            self.active_model = "scikit-learn"
            self.status_message = "Using the existing scikit-learn model."
            return True
        except Exception:
            self.model = None
            self.vectorizer = None
            self.metadata = {}
            logger.exception(
                "Could not load the scikit-learn artifact; trying the pure-Python fallback"
            )
            return False

    def _load_fallback_model(self):
        if not FALLBACK_MODEL_PATH.exists():
            return False
        try:
            model = load_pure_python_model(FALLBACK_MODEL_PATH)
        except (OSError, ValueError, TypeError, KeyError):
            self.model = None
            self.metadata = {}
            logger.exception("Could not load pure-Python fallback model at %s", FALLBACK_MODEL_PATH)
            return False

        self.model = model
        self.vectorizer = None
        self.metadata = model.metadata
        self.active_model = PURE_PYTHON_MODEL_NAME
        self.load_error = None
        self.status_message = (
            "Using the standard-library fallback model."
            if not getattr(self, "_prefer_sklearn", False)
            else "The scikit-learn model could not be loaded; using the standard-library fallback."
        )
        return True

    @property
    def ready(self):
        self.load()
        return self.model is not None

    def predict(self, text):
        self.load()
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Message text is required.")
        if len(text) > 100000:
            raise ValueError("Message exceeds the 100,000 character limit.")
        if self.model is None:
            raise RuntimeError(self.load_error or "The trained model is not available.")

        if getattr(self, "active_model", None) == PURE_PYTHON_MODEL_NAME:
            prediction = self.model.predict(text)
            features = None
        elif self.vectorizer is not None:
            features = self.vectorizer.transform([text])
            prediction = str(self.model.predict(features)[0]).lower()
        else:
            features = [preprocess_text(text)]
            prediction = str(self.model.predict(features)[0]).lower()
        label = "SPAM" if prediction == "spam" else "HAM"
        probability = None
        if (
            getattr(self, "active_model", None) != PURE_PYTHON_MODEL_NAME
            and self.metadata.get("probability_calibrated")
            and hasattr(self.model, "predict_proba")
        ):
            probabilities = self.model.predict_proba(features)[0]
            classes = list(self.model.classes_)
            if "spam" in classes:
                probability = float(probabilities[classes.index("spam")])

        words = self.explain(text, label)
        urls = re.findall(r"https?://[^\s<>\"']+", text, flags=re.I)
        url_indicators = self.inspect_urls(urls)
        suspicious = []
        patterns = {
            "urgent request": r"\b(urgent|immediately|action required)\b",
            "prize or reward": r"\b(prize|winner|congratulations|reward|free)\b",
            "credential request": r"\b(password|login|verify account|credit card)\b",
            "payment request": r"\b(pay|payment|invoice|transfer|wire)\b",
        }
        lower = text.lower()
        for name, pattern in patterns.items():
            if re.search(pattern, lower):
                suspicious.append(name)

        explanation = (
            "The message was classified as spam by the text model. Review the indicators below; this result is advisory."
            if label == "SPAM"
            else "The message was classified as ham by the text model. A ham result does not guarantee safety."
        )
        sender_match = re.search(r"(?im)^From:\s*(.+)$", text)
        sender_address = parseaddr(sender_match.group(1))[1] if sender_match else ""
        sender_domain = sender_address.rsplit("@", 1)[-1].lower() if "@" in sender_address else None
        return {
            "classification": label,
            "probability": probability,
            "important_words": words,
            "suspicious_patterns": suspicious,
            "urls": urls,
            "url_indicators": url_indicators,
            "sender_domain": sender_domain,
            "explanation": explanation,
            "model_version": self.metadata.get("model_version", "legacy-artifact"),
        }

    @staticmethod
    def inspect_urls(urls):
        indicators = []
        for value in urls:
            parsed = urlparse(value)
            host = parsed.hostname or ""
            if parsed.scheme.lower() != "https":
                indicators.append("Link is not HTTPS")
            if "@" in parsed.netloc:
                indicators.append("Link contains user information before the host")
            if host.startswith("xn--") or ".xn--" in host:
                indicators.append("Link uses an internationalized punycode domain")
            if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
                indicators.append("Link uses an IP address instead of a domain name")
        return list(dict.fromkeys(indicators))

    def explain(self, text, label):
        self.load()
        if self.model is None:
            return []
        if getattr(self, "active_model", None) == PURE_PYTHON_MODEL_NAME:
            return self.model.explain(text, label)
        try:
            if self.vectorizer is not None:
                vectorizer = self.vectorizer
                classifier = self.model
                vector = vectorizer.transform([text])
            else:
                vectorizer = self.model.named_steps["tfidf"]
                classifier = self.model.named_steps["classifier"]
                vector = vectorizer.transform([preprocess_text(text)])
            feature_names = vectorizer.get_feature_names_out()
            if not hasattr(classifier, "coef_"):
                return []
            coefficients = classifier.coef_[0]
            scores = vector.toarray()[0] * (coefficients if label == "SPAM" else -coefficients)
            indices = scores.argsort()[::-1][:8]
            return [str(feature_names[i]) for i in indices if scores[i] > 0]
        except (AttributeError, KeyError, ValueError):
            logger.exception("Could not generate feature explanation")
            return []


_service = None


def get_prediction_service():
    global _service
    if _service is None:
        _service = PredictionService()
    return _service


def parse_eml(file_bytes):
    message = BytesParser(policy=policy.default).parsebytes(file_bytes)
    sender = str(message.get("From", ""))
    subject = str(message.get("Subject", ""))
    body_parts = []
    for part in message.walk():
        if (
            part.get_content_type() == "text/plain"
            and not part.is_multipart()
            and part.get_content_disposition() != "attachment"
        ):
            try:
                content = part.get_content()
            except (LookupError, UnicodeDecodeError):
                payload = part.get_payload(decode=True) or b""
                content = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
            if isinstance(content, str):
                body_parts.append(content)
    return {"sender": sender, "subject": subject, "body": "\n".join(body_parts)}
