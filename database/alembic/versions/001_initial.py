"""Initial normalized schema.

Revision ID: 001_initial
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("name_key", sa.String(length=160), nullable=False),
        sa.Column("kind", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("name_key", name="uq_sources_name_key"),
    )
    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("brand", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("normalized_key", sa.String(length=220), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("brand", "model", name="uq_vehicle_brand_model"),
        sa.UniqueConstraint("normalized_key", name="uq_vehicles_normalized_key"),
    )
    op.create_table(
        "vehicle_specifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("vehicle_id", sa.Integer(), nullable=False),
        sa.Column("variant_key", sa.String(length=500), nullable=False),
        sa.Column("trim", sa.String(length=120), nullable=True),
        sa.Column("manufacturing_year", sa.Integer(), nullable=False),
        sa.Column("fuel_type", sa.String(length=30), nullable=False),
        sa.Column("transmission_type", sa.String(length=30), nullable=False),
        sa.Column("engine_displacement", sa.Float(), nullable=True),
        sa.Column("engine_cylinders", sa.Integer(), nullable=True),
        sa.Column("engine_info", sa.String(length=300), nullable=True),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("variant_key", name="uq_vehicle_specifications_variant_key"),
    )
    op.create_table(
        "listings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("specification_id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("mileage_km", sa.Integer(), nullable=False),
        sa.Column("asking_price_toman", sa.Integer(), nullable=False),
        sa.Column("transaction_price_toman", sa.Integer(), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("body_condition", sa.String(length=30), nullable=False),
        sa.Column("paint_condition", sa.String(length=30), nullable=False),
        sa.Column("accident_history", sa.Boolean(), nullable=True),
        sa.Column("external_id", sa.String(length=200), nullable=True),
        sa.Column("listing_url", sa.String(length=2000), nullable=True),
        sa.Column("listing_date", sa.Date(), nullable=False),
        sa.Column("last_update_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["specification_id"], ["vehicle_specifications.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("source_id", "external_id", name="uq_listing_source_external"),
        sa.UniqueConstraint("listing_url", name="uq_listings_listing_url"),
    )
    op.create_table(
        "price_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("price_type", sa.String(length=20), nullable=False),
        sa.Column("price_toman", sa.Integer(), nullable=False),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], ["listings.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "listing_id", "price_type", "observed_on", "price_toman",
            name="uq_price_history_observation",
        ),
    )
    op.create_index("ix_sources_name_key", "sources", ["name_key"], unique=True)
    op.create_index("ix_vehicles_normalized_key", "vehicles", ["normalized_key"], unique=True)
    op.create_index("ix_vehicle_specifications_vehicle_id", "vehicle_specifications", ["vehicle_id"])
    op.create_index("ix_vehicle_specifications_manufacturing_year", "vehicle_specifications", ["manufacturing_year"])
    op.create_index("ix_listings_specification_id", "listings", ["specification_id"])
    op.create_index("ix_listings_source_id", "listings", ["source_id"])
    op.create_index("ix_listings_city", "listings", ["city"])
    op.create_index("ix_listings_listing_date", "listings", ["listing_date"])
    op.create_index("ix_listings_spec_price", "listings", ["specification_id", "asking_price_toman"])
    op.create_index("ix_listings_city_price", "listings", ["city", "asking_price_toman"])
    op.create_index("ix_listings_mileage", "listings", ["mileage_km"])
    op.create_index("ix_price_history_listing_id", "price_history", ["listing_id"])
    op.create_index("ix_price_history_observed_on", "price_history", ["observed_on"])
    op.create_index("ix_price_history_listing_date", "price_history", ["listing_id", "observed_on"])


def downgrade() -> None:
    op.drop_table("price_history")
    op.drop_table("listings")
    op.drop_table("vehicle_specifications")
    op.drop_table("vehicles")
    op.drop_table("sources")
