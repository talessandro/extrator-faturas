"""Configuração da aplicação (variáveis de ambiente)."""

import os
from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ProvedorNome = Literal["claude", "deepseek"]

MODELOS_PADRAO: dict[ProvedorNome, tuple[str, str]] = {
    "claude": ("claude-haiku-5-5", "claude-sonnet-5-5"),
    "deepseek": ("deepseek-v4-flash", "deepseek-v4-pro"),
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
    _ler_ssm.cache_clear()


CHAVES_ENV: dict[ProvedorNome, str] = {
    "claude": "ANTHROPIC_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}

PARAM_SSM_ENV: dict[ProvedorNome, str] = {
    "claude": "SSM_PARAM_ANTHROPIC_API_KEY",
    "deepseek": "SSM_PARAM_DEEPSEEK_API_KEY",
}


@lru_cache
def _ler_ssm(parametro: str) -> str:
    import boto3
    from botocore.exceptions import ClientError

    cliente = boto3.client("ssm", region_name=os.environ.get("AWS_REGION"))
    try:
        valor = cliente.get_parameter(Name=parametro, WithDecryption=True)["Parameter"]["Value"]
    except ClientError as exc:
        raise ConfiguracaoInvalida(f"não foi possível ler o parâmetro SSM {parametro}") from exc
    return str(valor or "")


def obter_chave(provedor: ProvedorNome) -> str:
    """Lê a chave do provedor do ambiente ou do SSM; nunca de arquivo (RN-11)."""
    nome = CHAVES_ENV.get(provedor)
    if nome is None:
        raise ConfiguracaoInvalida("provedor desconhecido")
    chave = os.environ.get(nome)
    if chave:
        return chave
    parametro = os.environ.get(PARAM_SSM_ENV[provedor])
    if parametro:
        valor = _ler_ssm(parametro)
        if valor:
            return valor
    raise ConfiguracaoInvalida(f"{nome} ausente")


# Preços em USD por milhão de tokens (entrada, saída), conferidos nas docs em 2026-12-21.
# Haiku 5.5: preço de prompt até 100K tokens; acima disso, 5x (0.50/2.50).
PRECOS_POR_MILHAO: dict[str, tuple[Decimal, Decimal]] = {
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
    "claude-sonnet-5-5": (Decimal("2.00"), Decimal("10.00")),
    "deepseek-v4-flash": (Decimal("0.14"), Decimal("0.28")),
    "deepseek-v4-pro": (Decimal("0.435"), Decimal("0.87")),
}


def calcular_custo(modelo: str, tokens_entrada: int, tokens_saida: int) -> Decimal:
    """Custo em USD a partir dos tokens; modelo fora da tabela é erro de configuração."""
    preco = PRECOS_POR_MILHAO.get(modelo)
    if preco is None:
        raise ConfiguracaoInvalida(f"modelo sem preço na tabela: {modelo}")
    entrada, saida = preco
    if modelo == "claude-haiku-5-5" and tokens_entrada > 100_000:
        entrada, saida = Decimal("0.50"), Decimal("2.50")
    milhao = Decimal("1000000")
    custo = (entrada * tokens_entrada + saida * tokens_saida) / milhao
    return custo.quantize(Decimal("0.000001"))
