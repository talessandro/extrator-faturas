"""Cria os provedores principal e reserva segundo a flag LLM_PROVIDER (RN-09, RN-10)."""

from extrator_faturas.config import ConfiguracaoInvalida, ProvedorNome, Settings, obter_chave
from extrator_faturas.provedores.protocol import Provedor


def criar_provedor(provedor: ProvedorNome, modelo: str) -> Provedor:
    if provedor == "claude":
        from extrator_faturas.provedores.claude import ProvedorClaude

        return ProvedorClaude(modelo, obter_chave(provedor))
    if provedor == "deepseek":
        from extrator_faturas.provedores.deepseek import ProvedorDeepSeek

        return ProvedorDeepSeek(modelo, obter_chave(provedor))
    raise ConfiguracaoInvalida("provedor desconhecido")


def criar_par(settings: Settings) -> tuple[Provedor, Provedor]:
    return (
        criar_provedor(settings.llm_provider, settings.modelo_principal),
        criar_provedor(settings.llm_provider, settings.modelo_reserva),
    )
