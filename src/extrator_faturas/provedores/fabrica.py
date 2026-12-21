"""Cria os provedores principal e reserva segundo a flag LLM_PROVIDER (RN-09, RN-10)."""

from extrator_faturas.config import (
    CHAVES_ENV,
    ConfiguracaoInvalida,
    ProvedorNome,
    Settings,
    obter_chave,
)
from extrator_faturas.provedores.protocol import Provedor


def criar_provedor(provedor: ProvedorNome, modelo: str, chave: str | None = None) -> Provedor:
    if provedor not in CHAVES_ENV:
        raise ConfiguracaoInvalida("provedor desconhecido")
    chave_usada = chave if chave is not None else obter_chave(provedor)
    if provedor == "claude":
        from extrator_faturas.provedores.claude import ProvedorClaude

        return ProvedorClaude(modelo, chave_usada)
    from extrator_faturas.provedores.deepseek import ProvedorDeepSeek

    return ProvedorDeepSeek(modelo, chave_usada)


def criar_par(settings: Settings) -> tuple[Provedor, Provedor]:
    return (
        criar_provedor(settings.llm_provider, settings.modelo_principal),
        criar_provedor(settings.llm_provider, settings.modelo_reserva),
    )
