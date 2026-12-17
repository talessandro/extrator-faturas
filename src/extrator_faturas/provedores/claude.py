"""Adaptador do provedor Claude (Anthropic)."""

import os
import time
from decimal import Decimal
from typing import Any

from extrator_faturas.config import ConfiguracaoInvalida
from extrator_faturas.provedores.protocol import (
    PROMPT_EXTRACAO,
    RespostaInvalida,
    RespostaProvedor,
    campos_do_json,
)


class ProvedorClaude:
    def __init__(self, modelo: str) -> None:
        chave = os.environ.get("ANTHROPIC_API_KEY")
        if not chave:
            raise ConfiguracaoInvalida("ANTHROPIC_API_KEY ausente")
        from anthropic import Anthropic

        self._cliente = Anthropic(api_key=chave)
        self._modelo = modelo

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        inicio = time.perf_counter()
        resposta = self._cliente.messages.create(
            model=self._modelo,
            max_tokens=1024,
            messages=[{"role": "user", "content": PROMPT_EXTRACAO + texto_fatura}],
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        conteudo = "".join(getattr(b, "text", "") for b in resposta.content)
        try:
            campos: dict[str, Any] = campos_do_json(conteudo)
        except RespostaInvalida as exc:
            raise RespostaInvalida(
                str(exc), modelo=self._modelo, custo_usd=Decimal("0"), latencia_ms=latencia
            ) from exc
        # Custo real dos tokens entra na fase 2 (PA-02).
        return RespostaProvedor(
            campos=campos,
            modelo=self._modelo,
            custo_usd=Decimal("0"),
            latencia_ms=latencia,
        )
