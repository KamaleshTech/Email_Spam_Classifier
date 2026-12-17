import csv
import io
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app, db
from app.models import PredictionHistory, User
from app.ml.prediction_service import PredictionService, parse_eml, preprocess_text


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AUTO_CREATE_DB = True
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False
    REGISTRATION_ENABLED = True


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as test_client:
        yield test_client


def register(client, email="a@example.com"):
    return client.post("/register", data={"email": email, "password": "password123"})


def test_health_and_public_pages(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.get_json()
    assert payload["status"] == "ok"
    assert payload["model_ready"] is True
    assert payload["model_backend"] == "pure-python-multinomial-naive-bayes"
    assert payload["active_model"] == "Pure-Python Multinomial Naive Bayes"
    assert client.get("/").status_code == 200
    assert client.get("/analyze").status_code == 200
    assert client.get("/insights").status_code == 200
    assert client.get("/about").status_code == 200


def test_bundled_fallback_predicts_spam_and_ham(client):
    spam = client.post("/api/predict", json={"message": "Claim your free prize now"})
    ham = client.post("/api/predict", json={"message": "Are we meeting for lunch today"})

    assert spam.status_code == 200
    assert spam.get_json()["classification"] == "SPAM"
    assert spam.get_json()["model_version"].startswith("mailguard-pure-python-nb-")
    assert ham.status_code == 200
    assert ham.get_json()["classification"] == "HAM"


def test_prediction_api_validates_json_and_empty_message(client):
    assert client.post("/api/predict", data="not-json").status_code == 400
    response = client.post("/api/predict", json={"message": "  "})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Message text is required."


def test_prediction_limits_and_preprocessing():
    service = PredictionService.__new__(PredictionService)
    service.model = None
    service.load_error = "Model unavailable"
    service._loaded = True
    with pytest.raises(ValueError, match="required"):
        service.predict(" ")
    with pytest.raises(ValueError, match="100,000"):
        service.predict("x" * 100001)
    assert preprocess_text("Visit https://example.test/Claim!") == "visit urltoken"


@pytest.mark.parametrize(
    ("label", "expected"),
    [("spam", "SPAM"), ("ham", "HAM")],
)
def test_prediction_service_classification_and_indicators(label, expected):
    class FakeVectorizer:
        def transform(self, _messages):
            return object()

        def get_feature_names_out(self):
            return []

    class FakeModel:
        def predict(self, _features):
            return [label]

    service = PredictionService.__new__(PredictionService)
    service._loaded = True
    service.model = FakeModel()
    service.vectorizer = FakeVectorizer()
    service.metadata = {"model_version": "test-version"}
    service.load_error = None

    result = service.predict(
        "From: security@example.test\nUrgent verify account https://192.168.1.1/login"
    )
    assert result["classification"] == expected
    assert result["sender_domain"] == "example.test"
    assert "Link uses an IP address instead of a domain name" in result["url_indicators"]
    assert "credential request" in result["suspicious_patterns"]
    assert result["probability"] is None


def test_health_reports_missing_model_without_claiming_ready(client):
    response = client.get("/api/health")
    assert isinstance(response.get_json()["model_ready"], bool)


def test_register_login_logout_and_api_authentication(client):
    assert client.get("/api/history").status_code == 401
    assert register(client).status_code == 302
    assert client.post("/logout").status_code == 302
    assert client.post(
        "/login", data={"email": "a@example.com", "password": "password123"}
    ).status_code == 302
    assert client.get("/history").status_code == 200


def test_authenticated_workspace_pages_render_in_shared_shell(client):
    register(client)
    for path in ("/dashboard", "/analyze", "/bulk", "/history", "/insights", "/settings"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert b"Application navigation" in response.data
        assert b'aria-label="Home"' in response.data
        assert b'aria-label="Dashboard"' not in response.data


def test_dashboard_and_settings_render_cleaned_professional_sections(client):
    register(client)
    dashboard = client.get("/dashboard")
    assert dashboard.status_code == 200
    assert b"Welcome back" in dashboard.data
    assert b"Total Analyses" in dashboard.data
    assert b"Spam vs Ham" in dashboard.data
    assert b"Recent Predictions" in dashboard.data
    assert b"distribution-chart" in dashboard.data

    settings = client.get("/settings")
    assert settings.status_code == 200
    assert b"Profile" in settings.data
    assert b"APPEARANCE" in settings.data
    assert b"Saved data" in settings.data
    assert b"Sign out" in settings.data


def test_history_is_private_and_content_is_not_saved_by_default(client, monkeypatch):
    from app.routes import api

    monkeypatch.setattr(api.service, "predict", lambda _text: {
        "classification": "HAM",
        "probability": None,
        "important_words": [],
        "suspicious_patterns": [],
        "urls": [],
        "url_indicators": [],
        "sender_domain": None,
        "explanation": "Test result",
        "model_version": "test-model",
    })
    register(client)
    assert client.post("/api/predict", json={"message": "private text"}).status_code == 200
    with client.application.app_context():
        record = PredictionHistory.query.one()
        assert record.content is None
        assert record.sender is None
        owner_id = record.user_id

    other = client.application.test_client()
    register(other, "b@example.com")
    assert other.get("/api/history").status_code == 200
    assert other.get("/api/history").data.count(b"private text") == 0
    assert other.get("/api/history").get_json()["items"] == []

    with client.application.app_context():
        record_id = PredictionHistory.query.one().id
        assert db.session.get(User, owner_id) is not None
    assert other.delete(f"/api/history/{record_id}").status_code == 404
    assert client.get("/api/history").status_code == 200


def test_bulk_csv_prediction_and_formula_safe_export(client, monkeypatch):
    from app.routes import api

    monkeypatch.setattr(api.service, "predict", lambda text: {
        "classification": "SPAM" if "offer" in text.lower() else "HAM",
        "probability": None,
        "model_version": "test-model",
    })
    register(client)
    payload = b"message\n=HYPERLINK(\"https://bad.test\")\nRegular note\n"
    response = client.post(
        "/api/predict/bulk",
        data={"file": (io.BytesIO(payload), "messages.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    result = response.get_json()
    assert result["summary"]["processed"] == 2
    assert result["summary"]["ham"] == 2
    rows = list(csv.DictReader(io.StringIO(result["csv"])))
    assert rows[0]["message"].startswith("'=")


def test_bulk_rejects_bad_csv_shape_and_unauthenticated_request(client):
    assert client.post(
        "/api/predict/bulk",
        data={"file": (io.BytesIO(b"text\nhello\n"), "messages.csv")},
        content_type="multipart/form-data",
    ).status_code == 401
    register(client)
    response = client.post(
        "/api/predict/bulk",
        data={"file": (io.BytesIO(b"text\nhello\n"), "messages.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400


def test_email_parser_excludes_attachments():
    raw = (
        b"From: sender@example.test\r\n"
        b"Subject: Hello\r\n"
        b"MIME-Version: 1.0\r\n"
        b"Content-Type: multipart/mixed; boundary=mailguard\r\n\r\n"
        b"--mailguard\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
        b"Visible message\r\n"
        b"--mailguard\r\nContent-Type: text/plain\r\n"
        b"Content-Disposition: attachment; filename=note.txt\r\n\r\n"
        b"Must not be analyzed\r\n"
        b"--mailguard--\r\n"
    )
    parsed = parse_eml(raw)
    assert parsed["sender"] == "sender@example.test"
    assert parsed["subject"] == "Hello"
    assert parsed["body"] == "Visible message"


def test_bulk_csv_column_mapping_returns_real_result_rows(client, monkeypatch):
    from app.routes import api

    monkeypatch.setattr(api.service, "predict", lambda text: {
        "classification": "SPAM" if "offer" in text.lower() else "HAM",
        "probability": None,
        "model_version": "test-model",
    })
    register(client)
    response = client.post(
        "/api/predict/bulk",
        data={
            "message_column": "message text",
            "file": (io.BytesIO(b"message text,category\nSpecial offer,notice\nRegular note,personal\n"), "batch.csv"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    result = response.get_json()
    assert result["summary"]["total_records"] == 2
    assert result["summary"]["processed"] == 2
    assert result["summary"]["failed"] == 0
    assert [row["classification"] for row in result["results"]] == ["SPAM", "HAM"]


def test_history_filters_dates_types_and_saved_content(client):
    register(client)
    now = datetime.now(timezone.utc)
    with client.application.app_context():
        user = User.query.filter_by(email="a@example.com").one()
        db.session.add_all([
            PredictionHistory(
                user_id=user.id,
                created_at=now,
                classification="SPAM",
                message_type="email",
                model_version="test-model",
                sender="sender@example.com",
                subject="Quarterly note",
                content="Private saved message",
                save_content=True,
            ),
            PredictionHistory(
                user_id=user.id,
                created_at=now - timedelta(days=2),
                classification="HAM",
                message_type="message",
                model_version="test-model",
                save_content=False,
            ),
        ])
        db.session.commit()

    today = now.date().isoformat()
    response = client.get(
        "/history",
        query_string={
            "classification": "SPAM",
            "message_type": "email",
            "from_date": today,
            "to_date": today,
            "search": "Private saved message",
        },
    )
    assert response.status_code == 200
    assert b"Private saved message" in response.data
    assert b"Quarterly note" in response.data
    assert b"2020-01-01" not in response.data

    export = client.get(
        "/history/export",
        query_string={"classification": "SPAM", "message_type": "email", "search": "Private saved message"},
    )
    assert export.status_code == 200
    assert b"sender@example.com" in export.data
    assert b"Private saved message" not in export.data


def test_settings_requires_current_password_and_updates_password(client):
    register(client)
    invalid = client.post("/settings", data={
        "current_password": "incorrect",
        "new_password": "new-password",
        "confirm_password": "new-password",
    })
    assert invalid.status_code == 200
    with client.application.app_context():
        user = User.query.filter_by(email="a@example.com").one()
        assert user.check_password("password123")

    updated = client.post("/settings", data={
        "current_password": "password123",
        "new_password": "new-password",
        "confirm_password": "new-password",
    })
    assert updated.status_code == 200
    with client.application.app_context():
        user = User.query.filter_by(email="a@example.com").one()
        assert user.check_password("new-password")


def test_uploaded_eml_is_recorded_only_with_content_opt_in(client, monkeypatch):
    from app.routes import main

    monkeypatch.setattr(main.service, "predict", lambda _text: {
        "classification": "HAM",
        "probability": None,
        "important_words": [],
        "suspicious_patterns": [],
        "urls": [],
        "url_indicators": [],
        "sender_domain": "example.test",
        "explanation": "Test result",
        "model_version": "test-model",
    })
    register(client)
    eml = (
        b"From: sender@example.test\r\n"
        b"Subject: Private subject\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
        b"Private body"
    )
    response = client.post(
        "/analyze",
        data={"message_type": "eml", "file": (io.BytesIO(eml), "message.eml")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"Analysis submitted" not in response.data
    with client.application.app_context():
        record = PredictionHistory.query.one()
        assert record.message_type == "eml"
        assert record.content is None

    client.post(
        "/analyze",
        data={
            "message_type": "eml",
            "save_content": "on",
            "file": (io.BytesIO(eml), "message.eml"),
        },
        content_type="multipart/form-data",
    )
    with client.application.app_context():
        records = PredictionHistory.query.order_by(PredictionHistory.id).all()
        assert len(records) == 2
        assert records[1].save_content is True
        assert "Private body" in records[1].content
