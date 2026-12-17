"""Auxiliares comuns dos adaptadores de provedor."""

from decimal import Decimal
from typing import Any

from extrator_faturas.provedores.protocol import RespostaInvalida, RespostaProvedor, campos_do_json


def montar_resposta(conteudo: str, modelo: str, latencia_ms: int) -> RespostaProvedor:
    """Converte o texto do modelo em resposta; falha de parse carrega os metadados."""
    try:
        campos: dict[str, Any] = campos_do_json(conteudo)
    except RespostaInvalida as exc:
        # Custo real dos tokens entra na fase 2 (PA-02).
        raise RespostaInvalida(
            str(exc), modelo=modelo, custo_usd=Decimal("0"), latencia_ms=latencia_ms
        ) from exc
    return RespostaProvedor(
        campos=campos, modelo=modelo, custo_usd=Decimal("0"), latencia_ms=latencia_ms
    )
