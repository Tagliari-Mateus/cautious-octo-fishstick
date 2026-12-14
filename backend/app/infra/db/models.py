"""Modelos ORM das tabelas de catálogo e do cache de irradiância.

Os modelos são deliberadamente separados das entidades de domínio: a
conversão ocorre nos repositórios, mantendo o motor de cálculo livre de
dependências de persistência (RNF05).
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infra.db.base import Base


class PVModuleModel(Base):
    __tablename__ = "pv_modules"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    manufacturer: Mapped[str] = mapped_column(String(120), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    power_wp: Mapped[float] = mapped_column(Float, nullable=False)
    voc_v: Mapped[float] = mapped_column(Float, nullable=False)
    vmp_v: Mapped[float] = mapped_column(Float, nullable=False)
    isc_a: Mapped[float] = mapped_column(Float, nullable=False)
    imp_a: Mapped[float] = mapped_column(Float, nullable=False)
    temp_coeff_voc_pct_per_c: Mapped[float] = mapped_column(Float, nullable=False)
    temp_coeff_pmax_pct_per_c: Mapped[float] = mapped_column(Float, nullable=False)
    noct_c: Mapped[float] = mapped_column(Float, nullable=False)
    area_m2: Mapped[float] = mapped_column(Float, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class InverterModel(Base):
    __tablename__ = "inverters"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    manufacturer: Mapped[str] = mapped_column(String(120), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    nominal_ac_power_w: Mapped[float] = mapped_column(Float, nullable=False)
    max_dc_power_w: Mapped[float] = mapped_column(Float, nullable=False)
    max_dc_voltage_v: Mapped[float] = mapped_column(Float, nullable=False)
    mppt_min_voltage_v: Mapped[float] = mapped_column(Float, nullable=False)
    mppt_max_voltage_v: Mapped[float] = mapped_column(Float, nullable=False)
    max_input_current_a: Mapped[float] = mapped_column(Float, nullable=False)
    mppt_count: Mapped[int] = mapped_column(Integer, nullable=False)
    phases: Mapped[int] = mapped_column(Integer, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TariffModel(Base):
    __tablename__ = "tariffs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    distributor: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False)
    subgroup: Mapped[str] = mapped_column(String(8), nullable=False)
    energy_tariff_brl_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    tusd_fio_b_brl_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    reference_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class IrradianceCacheModel(Base):
    __tablename__ = "irradiance_cache"
    __table_args__ = (
        UniqueConstraint("latitude", "longitude", "source", name="uq_irradiance_point"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    monthly_hsp: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    annual_hsp: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_description: Mapped[str] = mapped_column(String(255), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
