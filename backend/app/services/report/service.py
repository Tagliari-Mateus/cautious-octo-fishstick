"""Renderização do memorial de cálculo em PDF com Jinja2 + WeasyPrint (RF11).

O WeasyPrint é importado sob demanda para que a API e os testes de domínio
funcionem em ambientes sem as bibliotecas nativas (Pango/HarfBuzz).
"""

from __future__ import annotations

from datetime import datetime

from jinja2 import Environment, PackageLoader, select_autoescape

from app import __version__
from app.domain.memorial import fmt
from app.services.simulation_service import SimulationOutcome

MONTH_NAMES_PT_BR = (
    "Jan",
    "Fev",
    "Mar",
    "Abr",
    "Mai",
    "Jun",
    "Jul",
    "Ago",
    "Set",
    "Out",
    "Nov",
    "Dez",
)


def _format_brl(value: float) -> str:
    """Moeda em reais; negativos com o sinal antes do símbolo (−R$ 1.234,56)."""
    return f"−R$ {fmt(-value)}" if value < 0 else f"R$ {fmt(value)}"


class ReportService:
    def __init__(self) -> None:
        self._env = Environment(
            loader=PackageLoader("app.services.report", "templates"),
            autoescape=select_autoescape(["html"]),
        )
        self._env.filters["brl"] = _format_brl
        self._env.filters["num"] = fmt

    def render_html(self, outcome: SimulationOutcome, generated_at: datetime | None = None) -> str:
        """Monta o HTML do memorial a partir do resultado da simulação."""
        template = self._env.get_template("memorial.html")
        return template.render(
            outcome=outcome,
            result=outcome.result,
            months=MONTH_NAMES_PT_BR,
            generated_at=generated_at or datetime.now(),
            version=__version__,
        )

    def render_pdf(self, outcome: SimulationOutcome, generated_at: datetime | None = None) -> bytes:
        """Converte o memorial em PDF (bytes)."""
        from weasyprint import HTML  # importação tardia: depende de bibliotecas nativas

        html = self.render_html(outcome, generated_at)
        return HTML(string=html).write_pdf()
