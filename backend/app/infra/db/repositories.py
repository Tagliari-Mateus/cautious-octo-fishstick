"""Implementações PostgreSQL das portas ``CatalogRepository`` e ``IrradianceCacheRepository``."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities import Inverter, IrradianceData, IrradianceSource, PVModule, Tariff
from app.infra.db.models import InverterModel, IrradianceCacheModel, PVModuleModel, TariffModel


def _to_module(row: PVModuleModel) -> PVModule:
    return PVModule(
        id=row.id,
        manufacturer=row.manufacturer,
        model=row.model,
        power_wp=row.power_wp,
        voc_v=row.voc_v,
        vmp_v=row.vmp_v,
        isc_a=row.isc_a,
        imp_a=row.imp_a,
        temp_coeff_voc_pct_per_c=row.temp_coeff_voc_pct_per_c,
        temp_coeff_pmax_pct_per_c=row.temp_coeff_pmax_pct_per_c,
        noct_c=row.noct_c,
        area_m2=row.area_m2,
    )


def _to_inverter(row: InverterModel) -> Inverter:
    return Inverter(
        id=row.id,
        manufacturer=row.manufacturer,
        model=row.model,
        nominal_ac_power_w=row.nominal_ac_power_w,
        max_dc_power_w=row.max_dc_power_w,
        max_dc_voltage_v=row.max_dc_voltage_v,
        mppt_min_voltage_v=row.mppt_min_voltage_v,
        mppt_max_voltage_v=row.mppt_max_voltage_v,
        max_input_current_a=row.max_input_current_a,
        mppt_count=row.mppt_count,
        phases=row.phases,
    )


def _to_tariff(row: TariffModel) -> Tariff:
    return Tariff(
        id=row.id,
        distributor=row.distributor,
        state=row.state,
        subgroup=row.subgroup,
        energy_tariff_brl_kwh=row.energy_tariff_brl_kwh,
        tusd_fio_b_brl_kwh=row.tusd_fio_b_brl_kwh,
        reference_date=row.reference_date,
        source=row.source,
    )


class SqlCatalogRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_modules(self) -> list[PVModule]:
        stmt = (
            select(PVModuleModel)
            .where(PVModuleModel.active.is_(True))
            .order_by(PVModuleModel.power_wp)
        )
        return [_to_module(row) for row in self._session.scalars(stmt)]

    def get_module(self, module_id: str) -> PVModule | None:
        row = self._session.get(PVModuleModel, module_id)
        return _to_module(row) if row is not None and row.active else None

    def list_inverters(self) -> list[Inverter]:
        stmt = (
            select(InverterModel)
            .where(InverterModel.active.is_(True))
            .order_by(InverterModel.nominal_ac_power_w)
        )
        return [_to_inverter(row) for row in self._session.scalars(stmt)]

    def list_tariffs(self) -> list[Tariff]:
        stmt = (
            select(TariffModel)
            .where(TariffModel.active.is_(True))
            .order_by(TariffModel.distributor)
        )
        return [_to_tariff(row) for row in self._session.scalars(stmt)]

    def get_tariff(self, tariff_id: str) -> Tariff | None:
        row = self._session.get(TariffModel, tariff_id)
        return _to_tariff(row) if row is not None and row.active else None


class SqlIrradianceCacheRepository:
    """Cache persistente da irradiância obtida na base externa (RNF04)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, latitude: float, longitude: float) -> IrradianceData | None:
        stmt = select(IrradianceCacheModel).where(
            IrradianceCacheModel.latitude == latitude,
            IrradianceCacheModel.longitude == longitude,
            IrradianceCacheModel.source == IrradianceSource.NASA_POWER.value,
        )
        row = self._session.scalars(stmt).first()
        if row is None:
            return None
        return IrradianceData(
            latitude=row.latitude,
            longitude=row.longitude,
            monthly_hsp=tuple(float(v) for v in row.monthly_hsp),
            annual_hsp=row.annual_hsp,
            source=IrradianceSource(row.source),
            source_description=row.source_description,
            is_approximate=False,
        )

    def save(self, data: IrradianceData) -> None:
        # Apenas dados da fonte primária são cacheados; valores aproximados não.
        if data.source is not IrradianceSource.NASA_POWER:
            return
        stmt = select(IrradianceCacheModel).where(
            IrradianceCacheModel.latitude == data.latitude,
            IrradianceCacheModel.longitude == data.longitude,
            IrradianceCacheModel.source == data.source.value,
        )
        row = self._session.scalars(stmt).first()
        if row is None:
            row = IrradianceCacheModel(
                latitude=data.latitude,
                longitude=data.longitude,
                source=data.source.value,
            )
            self._session.add(row)
        row.monthly_hsp = list(data.monthly_hsp)
        row.annual_hsp = data.annual_hsp
        row.source_description = data.source_description
        self._session.commit()
