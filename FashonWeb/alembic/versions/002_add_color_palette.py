"""Add color_palette column to garments table.

Revision ID: 002_add_color_palette
Revises: 001_initial_schema
Create Date: 2026-04-05 01:20:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "002_add_color_palette"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    """Add color_palette column to garments table."""
    op.add_column("garments", sa.Column("color_palette", sa.String(100), nullable=True))
    op.create_index("idx_garments_color_palette", "garments", ["color_palette"])


def downgrade():
    """Remove color_palette column from garments table."""
    op.drop_index("idx_garments_color_palette", table_name="garments")
    op.drop_column("garments", "color_palette")
