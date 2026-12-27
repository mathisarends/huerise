import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("alarms", sa.Column("name", sa.String()))
    op.add_column("alarm_runs", sa.Column("alarm_name", sa.String()))


def downgrade() -> None:
    op.drop_column("alarm_runs", "alarm_name")
    op.drop_column("alarms", "name")
