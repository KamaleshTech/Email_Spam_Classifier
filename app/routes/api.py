import csv
import io
import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app import db, limiter
from app.ml.prediction_service import get_prediction_service, parse_eml
from app.models import PredictionHistory

api_bp = Blueprint("api", __name__, url_prefix="/api")
service = get_prediction_service()
logger = logging.getLogger(__name__)
MAX_BULK_ROWS = 5000


def _json_object():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _save_content(data):
    return data.get("save_content", False) if isinstance(data.get("save_content", False), bool) else None


def _safe_spreadsheet_value(value):
    if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _record_prediction(result, message_type, text, save_content, sender=None, subject=None):
    if not current_user.is_authenticated:
        return
    db.session.add(PredictionHistory(
        user_id=current_user.id,
        classification=result["classification"],
        message_type=message_type,
        model_version=result["model_version"],
        sender=(sender or None) if save_content else None,
        subject=(subject or None) if save_content else None,
        content=text if save_content else None,
        save_content=save_content,
    ))
    db.session.commit()


@api_bp.post("/predict")
@limiter.limit("30/hour")
def predict():
    data = _json_object()
    save_content = _save_content(data) if data is not None else None
    if data is None or save_content is None:
        return jsonify(error="Expected a JSON object and boolean save_content value."), 400
    text = data.get("message", "")
    try:
        result = service.predict(text)
        _record_prediction(result, "message", text, save_content)
        return jsonify(result)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except RuntimeError as error:
        return jsonify(error=str(error)), 503


@api_bp.post("/predict/email")
@limiter.limit("30/hour")
def predict_email():
    data = _json_object()
    save_content = _save_content(data) if data is not None else None
    if data is None or save_content is None:
        return jsonify(error="Expected a JSON object and boolean save_content value."), 400
    sender = data.get("sender", "")
    subject = data.get("subject", "")
    body = data.get("body", "")
    if not all(isinstance(value, str) for value in (sender, subject, body)):
        return jsonify(error="Sender, subject, and body must be text."), 400
    sender, subject, body = sender.strip(), subject.strip(), body.strip()
    text = "\n".join(part for part in (
        f"From: {sender}" if sender else "",
        f"Subject: {subject}" if subject else "",
        body,
    ) if part)
    try:
        result = service.predict(text)
        _record_prediction(result, "email", text, save_content, sender, subject)
        result.update(sender=sender, subject=subject)
        return jsonify(result)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except RuntimeError as error:
        return jsonify(error=str(error)), 503


@api_bp.post("/predict/bulk")
@login_required
@limiter.limit("10/hour")
def predict_bulk():
    file = request.files.get("file")
    if file is None or not file.filename:
        return jsonify(error="A CSV file is required."), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify(error="Only CSV files are supported."), 400
    try:
        text = io.StringIO(file.stream.read().decode("utf-8-sig"), newline="")
        reader = csv.DictReader(text, strict=True)
        original_headers = reader.fieldnames or []
        normalized_headers = [
            name.strip() if isinstance(name, str) else ""
            for name in original_headers
        ]
        requested_column = request.form.get("message_column", "message").strip()
        normalized_column = requested_column.casefold()
        if normalized_column not in [header.casefold() for header in normalized_headers]:
            return jsonify(error="Choose a valid message column from the CSV header."), 400
        message_field = original_headers[
            [header.casefold() for header in normalized_headers].index(normalized_column)
        ]
        rows = []
        errors = []
        for index, row in enumerate(reader, start=2):
            if index > MAX_BULK_ROWS + 1:
                return jsonify(error=f"CSV cannot contain more than {MAX_BULK_ROWS} records."), 413
            message = (row.get(message_field) or "").strip()
            if not message:
                errors.append({"row": index, "error": "Empty message"})
                continue
            try:
                result = service.predict(message)
                rows.append({
                    "row": index,
                    "message": _safe_spreadsheet_value(message),
                    "classification": result["classification"],
                    "probability": result.get("probability"),
                    "model_version": result["model_version"],
                })
            except ValueError as error:
                errors.append({"row": index, "error": str(error)})
            except RuntimeError as error:
                return jsonify(error=str(error)), 503
        spam_count = sum(row["classification"] == "SPAM" for row in rows)
        ham_count = len(rows) - spam_count
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=["row", "message", "classification", "probability", "model_version"],
        )
        writer.writeheader()
        writer.writerows(rows)
        return jsonify({
            "summary": {
                "total_records": len(rows) + len(errors),
                "processed": len(rows),
                "spam": spam_count,
                "ham": ham_count,
                "spam_percentage": round(spam_count * 100 / len(rows), 2) if rows else 0,
                "failed": len(errors),
                "errors": errors,
            },
            "results": rows,
            "csv": output.getvalue(),
        })
    except UnicodeDecodeError:
        return jsonify(error="The CSV file must use UTF-8 encoding."), 400
    except csv.Error:
        return jsonify(error="The CSV file is malformed."), 400


@api_bp.post("/predict/eml")
@limiter.limit("20/hour")
def predict_eml():
    file = request.files.get("file")
    if file is None or not file.filename or not file.filename.lower().endswith(".eml"):
        return jsonify(error="An .eml file is required."), 400
    try:
        parsed = parse_eml(file.stream.read())
        text = "\n".join(part for part in (
            f"From: {parsed['sender']}" if parsed["sender"] else "",
            f"Subject: {parsed['subject']}" if parsed["subject"] else "",
            parsed["body"],
        ) if part)
        result = service.predict(text)
        save_content = request.form.get("save_content", "false").lower() in {"true", "on"}
        _record_prediction(
            result,
            "eml",
            text,
            save_content,
            parsed["sender"],
            parsed["subject"],
        )
        result.update(sender=parsed["sender"], subject=parsed["subject"])
        return jsonify(result)
    except RuntimeError as error:
        return jsonify(error=str(error)), 503
    except (ValueError, UnicodeError) as error:
        logger.info("Rejected malformed email upload: %s", error)
        return jsonify(error="Could not parse the uploaded email."), 400


@api_bp.get("/dashboard/summary")
@login_required
def dashboard_summary():
    base = PredictionHistory.query.filter_by(user_id=current_user.id)
    total = base.count()
    spam = base.filter_by(classification="SPAM").count()
    ham = total - spam
    recent = base.order_by(PredictionHistory.created_at.desc()).limit(8).all()
    return jsonify({
        "total": total,
        "spam": spam,
        "ham": ham,
        "spam_percentage": round(spam * 100 / total, 2) if total else 0,
        "recent": [{
            "id": row.id,
            "classification": row.classification,
            "message_type": row.message_type,
            "created_at": row.created_at.isoformat(),
            "model_version": row.model_version,
        } for row in recent],
    })


@api_bp.get("/dashboard/trends")
@login_required
def dashboard_trends():
    start = datetime.now(timezone.utc) - timedelta(days=30)
    rows = (PredictionHistory.query
            .filter(PredictionHistory.user_id == current_user.id,
                    PredictionHistory.created_at >= start)
            .all())
    daily = {}
    for row in rows:
        key = row.created_at.strftime("%Y-%m-%d")
        daily.setdefault(key, {"spam": 0, "ham": 0})
        daily[key]["ham" if row.classification == "HAM" else "spam"] += 1
    return jsonify({"trends": [
        {"date": date, "spam": values["spam"], "ham": values["ham"]}
        for date, values in sorted(daily.items())
    ]})


@api_bp.get("/history")
@login_required
def history_api():
    query = PredictionHistory.query.filter_by(user_id=current_user.id)
    classification = request.args.get("classification", "")
    search = request.args.get("search", "").strip()
    if classification in ("SPAM", "HAM"):
        query = query.filter_by(classification=classification)
    if search:
        query = query.filter(
            db.or_(PredictionHistory.subject.contains(search),
                   PredictionHistory.sender.contains(search))
        )
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)
    pagination = query.order_by(PredictionHistory.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify({
        "items": [{
            "id": row.id,
            "created_at": row.created_at.isoformat(),
            "classification": row.classification,
            "message_type": row.message_type,
            "model_version": row.model_version,
        } for row in pagination.items],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
    })


@api_bp.delete("/history/<int:record_id>")
@login_required
def delete_history(record_id):
    record = db.session.get(PredictionHistory, record_id)
    if record is None or record.user_id != current_user.id:
        return jsonify(error="History record not found."), 404
    db.session.delete(record)
    db.session.commit()
    return jsonify(status="deleted")


@api_bp.delete("/history")
@login_required
def clear_history():
    PredictionHistory.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return jsonify(status="cleared")


@api_bp.get("/model/metrics")
def model_metrics():
    service.load()
    return jsonify(service.metadata.get("test_metrics", {}))


@api_bp.get("/model/info")
def model_info():
    service.load()
    return jsonify(service.metadata)
