from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    history = db.relationship("PredictionHistory", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class PredictionHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, nullable=False, index=True, default=lambda: datetime.now(timezone.utc))
    classification = db.Column(db.String(10), nullable=False)
    message_type = db.Column(db.String(20), nullable=False, default="message")
    model_version = db.Column(db.String(50), nullable=False)
    sender = db.Column(db.String(255), nullable=True)
    subject = db.Column(db.String(500), nullable=True)
    content = db.Column(db.Text, nullable=True)
    save_content = db.Column(db.Boolean, nullable=False, default=False)
    user = db.relationship("User", back_populates="history")
