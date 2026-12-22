"""Auxiliares comuns dos adaptadores de provedor."""

from typing import Any

from extrator_faturas.config import calcular_custo
from extrator_faturas.provedores.protocol import RespostaInvalida, RespostaProvedor, campos_do_json


def montar_resposta(
    conteudo: str,
    modelo: str,
    latencia_ms: int,
    tokens_entrada: int = 0,
    tokens_saida: int = 0,
) -> RespostaProvedor:
    """Converte o texto do modelo em resposta; falha de parse carrega os metadados."""
    custo = calcular_custo(modelo, tokens_entrada, tokens_saida)
    try:
        campos: dict[str, Any] = campos_do_json(conteudo)
    except RespostaInvalida as exc:
        raise RespostaInvalida(
            str(exc), modelo=modelo, custo_usd=custo, latencia_ms=latencia_ms
        ) from exc
    return RespostaProvedor(campos=campos, modelo=modelo, custo_usd=custo, latencia_ms=latencia_ms)
