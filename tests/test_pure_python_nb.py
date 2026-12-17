import csv
import json

import pytest

from scripts.pure_python_nb import (
    PurePythonMultinomialNB,
    load_model,
    stratified_split,
    tokenize,
    train_and_save,
)


@pytest.fixture
def trained_fallback(tmp_path):
    dataset_path = tmp_path / "messages.csv"
    examples = [
        ("ham", "Are we meeting for lunch today"),
        ("ham", "Please call me after the meeting"),
        ("ham", "Your appointment is confirmed for tomorrow"),
        ("ham", "Review the notes after class"),
        ("ham", "Send the report when it is ready"),
        ("ham", "See you at the station at six"),
        ("ham", "Thanks for helping with the project"),
        ("ham", "Bring the book to class"),
        ("ham", "Are you free to talk this evening"),
        ("ham", "The meeting moved to Friday morning"),
        ("spam", "Claim your free prize now"),
        ("spam", "Congratulations you have won cash"),
        ("spam", "Urgent win a free gift today"),
        ("spam", "Get your reward by clicking here"),
        ("spam", "Special offer claim your bonus"),
        ("spam", "Winner call now for your prize"),
        ("spam", "Free entry to win a cash award"),
        ("spam", "You have been selected for a reward"),
        ("spam", "Limited time offer win money"),
        ("spam", "Claim bonus cash now"),
    ]
    with dataset_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label", "message"])
        writer.writerows(examples)

    model_path = tmp_path / "fallback.json"
    metadata = train_and_save(dataset_path, model_path, seed=7)
    return model_path, metadata


def test_training_saves_json_with_metrics_from_held_out_data(trained_fallback):
    model_path, metadata = trained_fallback
    with model_path.open(encoding="utf-8") as handle:
        saved = json.load(handle)

    assert saved["algorithm"] == "multinomial_naive_bayes"
    assert metadata["dataset"]["training_samples"] + metadata["dataset"]["test_samples"] == 20
    assert sum(map(sum, metadata["confusion_matrix"]["values"])) == metadata["dataset"]["test_samples"]
    assert 0 <= metadata["test_metrics"]["accuracy"] <= 1
    assert metadata["training_configuration"]["vocabulary_fit_on"] == "training split only"


def test_model_load_and_spam_ham_predictions(trained_fallback):
    model_path, _ = trained_fallback
    model = load_model(model_path)

    assert isinstance(model, PurePythonMultinomialNB)
    assert model.predict("claim your free prize now") == "spam"
    assert model.predict("are we meeting for lunch today") == "ham"
    assert "claim" in model.explain("claim your free prize now", "SPAM")
    assert set(model.predict_proba("claim a prize")) == {"ham", "spam"}
    assert sum(model.predict_proba("claim a prize").values()) == pytest.approx(1.0)


def test_split_keeps_test_only_tokens_out_of_training_vocabulary():
    records = [
        ("ham alphaone", "ham"),
        ("ham alphatwo", "ham"),
        ("ham alphathree", "ham"),
        ("spam betaone", "spam"),
        ("spam betatwo", "spam"),
        ("spam betathree", "spam"),
    ]
    training, testing = stratified_split(records, test_size=0.34, seed=2)
    model = PurePythonMultinomialNB.fit(
        [message for message, _ in training],
        [label for _, label in training],
    )
    training_tokens = {
        token for message, _ in training for token in tokenize(message)
    }
    test_only_tokens = {
        token
        for message, _ in testing
        for token in tokenize(message)
        if token not in training_tokens
    }

    assert test_only_tokens
    assert model.vocabulary.isdisjoint(test_only_tokens)


def test_invalid_dataset_labels_are_rejected(tmp_path):
    dataset_path = tmp_path / "invalid.csv"
    dataset_path.write_text(
        "label,message\nham,hello\nspam,offer\nunknown,other\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="at least two unique messages per class"):
        train_and_save(dataset_path, tmp_path / "model.json")


def test_training_rejects_conflicting_labels_for_duplicate_messages(tmp_path):
    dataset_path = tmp_path / "conflicting.csv"
    dataset_path.write_text(
        "label,message\nham,Same message\nspam,Same message\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="conflicting ham and spam labels"):
        train_and_save(dataset_path, tmp_path / "model.json")


def test_prediction_service_uses_fallback_without_loading_sklearn(
    trained_fallback, monkeypatch
):
    from app.ml import prediction_service

    model_path, _ = trained_fallback
    monkeypatch.setattr(prediction_service, "FALLBACK_MODEL_PATH", model_path)
    monkeypatch.setattr(
        prediction_service.PredictionService,
        "_load_sklearn_model",
        lambda _service: pytest.fail("The fallback should avoid importing sklearn."),
    )
    monkeypatch.delenv("MAILGUARD_PREFER_SKLEARN", raising=False)
    service = prediction_service.PredictionService()

    assert service.ready
    assert service.active_model == prediction_service.PURE_PYTHON_MODEL_NAME
    assert service.predict("claim your free prize now")["classification"] == "SPAM"


def test_prediction_service_falls_back_when_sklearn_loading_fails(
    trained_fallback, tmp_path, monkeypatch
):
    import joblib

    from app.ml import prediction_service

    model_path, _ = trained_fallback
    monkeypatch.setattr(prediction_service, "FALLBACK_MODEL_PATH", model_path)
    monkeypatch.setattr(prediction_service, "MODEL_PATH", tmp_path / "blocked.pkl")
    (tmp_path / "blocked.pkl").write_bytes(b"existing but blocked")
    monkeypatch.setattr(
        joblib,
        "load",
        lambda _path: (_ for _ in ()).throw(ImportError("native extension blocked")),
    )
    monkeypatch.setenv("MAILGUARD_PREFER_SKLEARN", "1")
    service = prediction_service.PredictionService()

    assert service.ready
    assert service.active_model == prediction_service.PURE_PYTHON_MODEL_NAME
    assert "could not be loaded" in service.status_message
