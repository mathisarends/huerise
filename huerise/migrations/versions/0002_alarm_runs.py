import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "alarm_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("alarm_id", sa.Uuid()),
        sa.Column("parent_id", sa.Uuid()),
        sa.Column("scheduled_utc", sa.Integer(), nullable=False),
        sa.Column("wake_utc", sa.Integer(), nullable=False),
        sa.Column("profile", sa.String()),
        sa.Column("scene", sa.String(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("target", sa.String()),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("started_utc", sa.Integer()),
        sa.Column("finished_utc", sa.Integer()),
        sa.Column("updated_utc", sa.Integer(), nullable=False),
        sa.Column("next_check_utc", sa.Integer()),
        sa.Column("last_error", sa.String()),
        sa.Column("revision", sa.Integer(), nullable=False),
    )
    for column in ("alarm_id", "scheduled_utc", "next_check_utc"):
        op.create_index(f"ix_alarm_runs_{column}", "alarm_runs", [column])


def downgrade() -> None:
    op.drop_table("alarm_runs")
