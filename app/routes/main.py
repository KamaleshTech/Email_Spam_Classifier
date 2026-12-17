import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from flask import Blueprint, render_template, request, Response
from flask_login import current_user, login_required

from app import db
from app.models import PredictionHistory
from app.ml.prediction_service import get_prediction_service, parse_eml

main_bp = Blueprint("main", __name__)
service = get_prediction_service()


def _safe_export_value(value):
    if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@main_bp.route("/")
def home():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@main_bp.route("/analyze", methods=["GET", "POST"])
def analyze():
    result = None
    if request.method == "POST":
        message_type = request.form.get("message_type", "message")
        if message_type not in ("message", "email", "eml"):
            message_type = "message"
        sender = request.form.get("sender", "").strip()
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        try:
            uploaded_file = request.files.get("file")
            if message_type == "eml":
                if uploaded_file is None or not uploaded_file.filename or not uploaded_file.filename.lower().endswith(".eml"):
                    raise ValueError("An .eml file is required.")
                parsed = parse_eml(uploaded_file.stream.read())
                sender = parsed["sender"]
                subject = parsed["subject"]
                body = parsed["body"]
            text = body or request.form.get("message", "").strip()
            if subject:
                text = f"Subject: {subject}\n{text}"
            if sender:
                text = f"From: {sender}\n{text}"
            result = service.predict(text)
            result["analyzed_at"] = datetime.now(timezone.utc).isoformat()
            save_content = request.form.get("save_content") == "on"
            if current_user.is_authenticated:
                record = PredictionHistory(
                    user_id=current_user.id,
                    classification=result["classification"],
                    message_type=message_type,
                    model_version=result["model_version"],
                    sender=(sender or None) if save_content else None,
                    subject=(subject or None) if save_content else None,
                    content=text if save_content else None,
                    save_content=save_content,
                )
                db.session.add(record)
                db.session.commit()
        except (ValueError, RuntimeError, UnicodeError) as error:
            result = {"error": str(error)}
    return render_template("analyze.html", result=result)


@main_bp.route("/bulk", methods=["GET", "POST"])
@login_required
def bulk():
    return render_template("bulk.html")


def _filtered_history_query():
    query = PredictionHistory.query.filter_by(user_id=current_user.id)
    filters = {
        "search": request.args.get("search", "").strip(),
        "classification": request.args.get("classification", ""),
        "message_type": request.args.get("message_type", ""),
        "from_date": request.args.get("from_date", ""),
        "to_date": request.args.get("to_date", ""),
        "sort": request.args.get("sort", "date"),
        "direction": request.args.get("direction", "desc"),
    }
    filter_error = None

    if filters["classification"] in ("SPAM", "HAM"):
        query = query.filter_by(classification=filters["classification"])
    if filters["message_type"] in ("message", "email", "eml"):
        query = query.filter_by(message_type=filters["message_type"])
    if filters["search"]:
        search = filters["search"]
        query = query.filter(
            db.or_(
                PredictionHistory.subject.contains(search),
                PredictionHistory.sender.contains(search),
                db.and_(
                    PredictionHistory.save_content.is_(True),
                    PredictionHistory.content.contains(search),
                ),
            )
        )

    start_date = end_date = None
    try:
        if filters["from_date"]:
            start_date = date.fromisoformat(filters["from_date"])
        if filters["to_date"]:
            end_date = date.fromisoformat(filters["to_date"])
    except ValueError:
        filter_error = "Enter dates in the format YYYY-MM-DD."

    if not filter_error and start_date and end_date and start_date > end_date:
        filter_error = "The start date must be on or before the end date."
    if not filter_error:
        if start_date:
            query = query.filter(
                PredictionHistory.created_at
                >= datetime.combine(start_date, time.min, tzinfo=timezone.utc)
            )
        if end_date:
            query = query.filter(
                PredictionHistory.created_at
                < datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=timezone.utc)
            )

    sort_columns = {
        "date": PredictionHistory.created_at,
        "classification": PredictionHistory.classification,
        "type": PredictionHistory.message_type,
    }
    sort_column = sort_columns.get(filters["sort"], PredictionHistory.created_at)
    sort_order = sort_column.asc() if filters["direction"] == "asc" else sort_column.desc()
    query = query.order_by(sort_order, PredictionHistory.id.desc())
    return query, filters, filter_error


@main_bp.route("/history")
@login_required
def history():
    query, filters, filter_error = _filtered_history_query()
    page = max(request.args.get("page", 1, type=int), 1)
    pagination = query.paginate(page=page, per_page=20, error_out=False)
    return render_template(
        "history.html",
        pagination=pagination,
        filters=filters,
        filter_error=filter_error,
    )


@main_bp.route("/history/export")
@login_required
def history_export():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "classification", "message_type", "model_version", "sender", "subject"])
    records, _, _ = _filtered_history_query()
    for record in records:
        writer.writerow([record.created_at.isoformat(), record.classification, record.message_type,
                         record.model_version, _safe_export_value(record.sender or ""),
                         _safe_export_value(record.subject or "")])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=mailguard-history.csv"})


@main_bp.route("/insights")
def insights():
    service.load()
    metadata = service.metadata
    return render_template("insights.html", metadata=metadata)


@main_bp.route("/about")
def about():
    return render_template("about.html")
