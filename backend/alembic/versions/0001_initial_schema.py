"""Esquema inicial: catálogos de módulos, inversores, tarifas e cache de irradiância.

Revision ID: 0001
Revises:
Create Date: 2026-09-15
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pv_modules",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("manufacturer", sa.String(120), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("power_wp", sa.Float, nullable=False),
        sa.Column("voc_v", sa.Float, nullable=False),
        sa.Column("vmp_v", sa.Float, nullable=False),
        sa.Column("isc_a", sa.Float, nullable=False),
        sa.Column("imp_a", sa.Float, nullable=False),
        sa.Column("temp_coeff_voc_pct_per_c", sa.Float, nullable=False),
        sa.Column("temp_coeff_pmax_pct_per_c", sa.Float, nullable=False),
        sa.Column("noct_c", sa.Float, nullable=False),
        sa.Column("area_m2", sa.Float, nullable=False),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "inverters",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("manufacturer", sa.String(120), nullable=False),
        sa.Column("model", sa.String(120), nullable=False),
        sa.Column("nominal_ac_power_w", sa.Float, nullable=False),
        sa.Column("max_dc_power_w", sa.Float, nullable=False),
        sa.Column("max_dc_voltage_v", sa.Float, nullable=False),
        sa.Column("mppt_min_voltage_v", sa.Float, nullable=False),
        sa.Column("mppt_max_voltage_v", sa.Float, nullable=False),
        sa.Column("max_input_current_a", sa.Float, nullable=False),
        sa.Column("mppt_count", sa.Integer, nullable=False),
        sa.Column("phases", sa.Integer, nullable=False),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "tariffs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("distributor", sa.String(120), nullable=False),
        sa.Column("state", sa.String(2), nullable=False),
        sa.Column("subgroup", sa.String(8), nullable=False),
        sa.Column("energy_tariff_brl_kwh", sa.Float, nullable=False),
        sa.Column("tusd_fio_b_brl_kwh", sa.Float, nullable=False),
        sa.Column("reference_date", sa.Date, nullable=False),
        sa.Column("source", sa.String(255), nullable=False, server_default=""),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "irradiance_cache",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("latitude", sa.Float, nullable=False),
        sa.Column("longitude", sa.Float, nullable=False),
        sa.Column("monthly_hsp", sa.JSON, nullable=False),
        sa.Column("annual_hsp", sa.Float, nullable=False),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("source_description", sa.String(255), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("latitude", "longitude", "source", name="uq_irradiance_point"),
    )


def downgrade() -> None:
    op.drop_table("irradiance_cache")
    op.drop_table("tariffs")
    op.drop_table("inverters")
    op.drop_table("pv_modules")
