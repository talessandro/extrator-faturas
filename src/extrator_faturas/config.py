"""Configuração da aplicação (variáveis de ambiente)."""

import os
from functools import lru_cache
from typing import Literal

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ProvedorNome = Literal["claude", "deepseek"]

MODELOS_PADRAO: dict[ProvedorNome, tuple[str, str]] = {
    "claude": ("claude-haiku-5-5", "claude-sonnet-5-5"),
    "deepseek": ("deepseek-chat", "deepseek-reasoner"),
}


class ConfiguracaoInvalida(Exception):
    """Configuração ausente ou inválida; o pedido falha sem chamar o modelo."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    llm_provider: ProvedorNome
    llm_primary_model: str | None = None
    llm_fallback_model: str | None = None

    @property
    def modelo_principal(self) -> str:
        principal, _ = MODELOS_PADRAO[self.llm_provider]
        return self.llm_primary_model or principal

    @property
    def modelo_reserva(self) -> str:
        _, reserva = MODELOS_PADRAO[self.llm_provider]
        return self.llm_fallback_model or reserva


@lru_cache
def obter_settings() -> Settings:
    try:
        # llm_provider é obrigatório e vem do ambiente (LLM_PROVIDER), não do construtor.
        return Settings()  # type: ignore[call-arg]
    except ValidationError as exc:
        campos = ", ".join(str(erro["loc"][0]) for erro in exc.errors() if erro.get("loc"))
        raise ConfiguracaoInvalida(f"configuração inválida: {campos or 'ambiente'}") from exc


def limpar_cache_settings() -> None:
    obter_settings.cache_clear()


CHAVES_ENV: dict[ProvedorNome, str] = {
    "claude": "ANTHROPIC_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}


def obter_chave(provedor: ProvedorNome) -> str:
    """Lê a chave do provedor só do ambiente; nunca de arquivo (RN-11)."""
    nome = CHAVES_ENV.get(provedor)
    if nome is None:
        raise ConfiguracaoInvalida("provedor desconhecido")
    chave = os.environ.get(nome)
    if not chave:
        raise ConfiguracaoInvalida(f"{nome} ausente")
    return chave
