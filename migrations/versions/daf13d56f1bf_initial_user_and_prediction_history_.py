"""Initial user and prediction history schema

Revision ID: daf13d56f1bf
Revises:Create Date: 2026-12-17 15:20:47.285653

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision ='daf13d56f1bf'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    tables = set(inspector.get_table_names())
    if "user" not in tables:
        op.create_table(
            "user",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    if "prediction_history" not in tables:
        op.create_table(
            "prediction_history",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("classification", sa.String(length=10), nullable=False),
            sa.Column("message_type", sa.String(length=20), nullable=False),
            sa.Column("model_version", sa.String(length=50), nullable=False),
            sa.Column("sender", sa.String(length=255), nullable=True),
            sa.Column("subject", sa.String(length=500), nullable=True),
            sa.Column("content", sa.Text(), nullable=True),
            sa.Column("save_content", sa.Boolean(), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    inspector = sa.inspect(connection)
    indexes = {
        table: {index["name"] for index in inspector.get_indexes(table)}
        for table in ("user", "prediction_history")
    }
    if "ix_user_email" not in indexes["user"]:
        op.create_index("ix_user_email", "user", ["email"], unique=True)
    if "ix_prediction_history_created_at" not in indexes["prediction_history"]:
        op.create_index("ix_prediction_history_created_at", "prediction_history", ["created_at"])
    if "ix_prediction_history_user_id" not in indexes["prediction_history"]:
        op.create_index("ix_prediction_history_user_id", "prediction_history", ["user_id"])


def downgrade():
    # Keep existing account and prediction data intact during rollback.
    pass
