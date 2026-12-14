"""Caso de uso principal: simular o dimensionamento e gerar o memorial em PDF."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Response

from app.api.deps import ReportDep, SimulationDep
from app.api.v1.schemas import ErrorResponse, SimulationRequest, SimulationResponse
from app.domain.simulation import SimulationPremises
from app.services.simulation_service import SimulationCommand, TariffOverride

router = APIRouter(prefix="/simulations", tags=["Simulação"])

_ERROR_RESPONSES = {
    422: {"model": ErrorResponse, "description": "Entrada inválida ou restrição do cálculo"},
}


def _to_command(payload: SimulationRequest) -> SimulationCommand:
    """Converte o esquema da API no comando da camada de aplicação."""
    premises_in = payload.premises
    premises = SimulationPremises(
        installation_year=premises_in.installation_year or date.today().year,
        performance_ratio=premises_in.performance_ratio,
        degradation_rate=premises_in.degradation_rate,
        analysis_years=premises_in.analysis_years,
        cost_per_kwp_brl=premises_in.cost_per_kwp_brl,
        discount_rate=premises_in.discount_rate,
        apply_fio_b=premises_in.apply_fio_b,
        min_ambient_temp_c=premises_in.min_ambient_temp_c,
        max_ambient_temp_c=premises_in.max_ambient_temp_c,
        min_dc_ac_ratio=premises_in.min_dc_ac_ratio,
        max_dc_ac_ratio=premises_in.max_dc_ac_ratio,
    )
    override = (
        TariffOverride(
            energy_tariff_brl_kwh=payload.tariff_override.energy_tariff_brl_kwh,
            tusd_fio_b_brl_kwh=payload.tariff_override.tusd_fio_b_brl_kwh,
        )
        if payload.tariff_override
        else None
    )
    return SimulationCommand(
        monthly_consumption_kwh=tuple(payload.monthly_consumption_kwh),
        connection_type=payload.connection_type,
        latitude=payload.location.latitude,
        longitude=payload.location.longitude,
        available_area_m2=payload.available_area_m2,
        premises=premises,
        module_id=payload.module_id,
        tariff_id=payload.tariff_id,
        tariff_override=override,
    )


@router.post(
    "",
    response_model=SimulationResponse,
    responses=_ERROR_RESPONSES,
    summary="Simular dimensionamento",
    description=(
        "Executa o pré-dimensionamento completo: consumo faturável, irradiância, potência e "
        "módulos, verificação de área, seleção do inversor, geração e retorno financeiro. "
        "A resposta inclui o memorial com todas as etapas e premissas."
    ),
)
def simulate(payload: SimulationRequest, service: SimulationDep) -> SimulationResponse:
    outcome = service.simulate(_to_command(payload))
    return SimulationResponse.from_outcome(outcome)


@router.post(
    "/report",
    responses={**_ERROR_RESPONSES, 200: {"content": {"application/pdf": {}}}},
    summary="Gerar memorial de cálculo em PDF",
    response_class=Response,
)
def simulate_report(
    payload: SimulationRequest, service: SimulationDep, report: ReportDep
) -> Response:
    outcome = service.simulate(_to_command(payload))
    pdf = report.render_pdf(outcome)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="memorial-de-calculo.pdf"'},
    )
