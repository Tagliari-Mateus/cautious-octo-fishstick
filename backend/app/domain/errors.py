"""Erros de domínio levantados pelo motor de cálculo.

As mensagens são escritas em português, pois são exibidas diretamente ao
consumidor final pela interface web.
"""


class DomainError(Exception):
    """Erro base do domínio. A mensagem é adequada para exibição ao usuário."""

    code: str = "domain_error"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class InvalidInputError(DomainError):
    """Dados de entrada fora do intervalo aceito pelo cálculo."""

    code = "invalid_input"


class InsufficientConsumptionDataError(DomainError):
    """Nenhum mês com consumo acima do custo de disponibilidade (RF03)."""

    code = "insufficient_consumption_data"


class InsufficientAreaError(DomainError):
    """A área útil disponível não comporta nem um único módulo (RF07)."""

    code = "insufficient_area"


class NoCompatibleInverterError(DomainError):
    """Nenhum inversor do catálogo atende às restrições elétricas (RF08)."""

    code = "no_compatible_inverter"
