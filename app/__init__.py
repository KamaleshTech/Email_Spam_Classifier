import os
from flask import Flask, jsonify, redirect, request, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address)
csrf = CSRFProtect()


def create_app(config_object=None):
    flask_options = {
        "template_folder": "../templates",
        "static_folder": "../static",
    }
    # Vercel's deployed source directory is read-only. Use its writable
    # temporary filesystem for SQLite's instance directory on serverless.
    if os.environ.get("VERCEL") == "1":
        flask_options["instance_path"] = os.environ.get(
            "INSTANCE_PATH", "/tmp/mailguard-instance"
        )

    app = Flask(__name__, **flask_options)
    app.config.from_object(config_object or "config.Config")
    if not app.config.get("SECRET_KEY"):
        if os.environ.get("APP_ENV", "development").lower() == "production":
            raise RuntimeError("SECRET_KEY must be configured in production.")
        app.config["SECRET_KEY"] = "local-development-only-change-this"
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    limiter.init_app(app)
    csrf.init_app(app)
    login_manager.login_view = "auth.login"

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return jsonify(error="Authentication is required."), 401
        return redirect(url_for("auth.login"))

    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.api import api_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    os.makedirs(app.instance_path, exist_ok=True)
    if app.config.get("AUTO_CREATE_DB", False):
        with app.app_context():
            db.create_all()

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error="File is too large. Maximum size is 5 MB."), 413

    @app.errorhandler(429)
    def rate_limit(_error):
        return jsonify(error="Too many requests. Please try again later."), 429

    @app.get("/api/health")
    def health():
        from app.ml.prediction_service import get_prediction_service
        service = get_prediction_service()
        model_ready = service.ready
        return jsonify(
            status="ok",
            model_ready=model_ready,
            active_model=(
                service.metadata.get("selected_model") if model_ready else None
            ),
            model_backend=service.active_model,
            model_version=service.metadata.get("model_version"),
            model_message=(
                service.status_message if model_ready else service.load_error
            ),
        )

    return app
