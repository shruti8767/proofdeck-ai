"""Mark existing decks for a transactional evidence refresh on first access."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "presentations",
        sa.Column(
            "verification_version", sa.Integer(), nullable=False, server_default="0"
        ),
    )


def downgrade():
    op.drop_column("presentations", "verification_version")
