"""Initial database schema creation.

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-04-04 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """Create initial schema with garments and annotations tables."""
    
    # Create garments table
    op.create_table(
        "garments",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("image_path", sa.String(512), nullable=False, unique=True),
        sa.Column("garment_type", sa.String(100)),
        sa.Column("style", sa.String(100)),
        sa.Column("material", sa.String(100)),
        sa.Column("color", sa.String(100)),
        sa.Column("pattern", sa.String(100)),
        sa.Column("season", sa.String(50)),
        sa.Column("occasion", sa.String(100)),
        sa.Column("consumer_profile", sa.String(255)),
        sa.Column("trend_notes", sa.Text),
        sa.Column("location_context", sa.String(255)),
        sa.Column("description", sa.Text),
        sa.Column("raw_json", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("is_deleted", sa.Integer, default=0),
    )

    # Create indexes on garments
    op.create_index("idx_garments_created_at", "garments", ["created_at"])
    op.create_index("idx_garments_color", "garments", ["color"])
    op.create_index("idx_garments_season", "garments", ["season"])
    op.create_index("idx_garments_garment_type", "garments", ["garment_type"])
    op.create_index("idx_garments_style", "garments", ["style"])
    op.create_index("idx_garments_color_season", "garments", ["color", "season"])

    # Create annotations table
    op.create_table(
        "annotations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("garment_id", sa.Integer, sa.ForeignKey("garments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tags", sa.String(512)),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Create indexes on annotations
    op.create_index("idx_annotations_garment_id", "annotations", ["garment_id"])


def downgrade():
    """Drop all tables."""
    op.drop_table("annotations")
    op.drop_table("garments")
