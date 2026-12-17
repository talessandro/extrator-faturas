"""Adaptador do provedor DeepSeek (API compatível com OpenAI)."""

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


class ProvedorDeepSeek:
    def __init__(self, modelo: str) -> None:
        chave = os.environ.get("DEEPSEEK_API_KEY")
        if not chave:
            raise ConfiguracaoInvalida("DEEPSEEK_API_KEY ausente")
        from openai import OpenAI

        self._cliente = OpenAI(api_key=chave, base_url="https://api.deepseek.com")
        self._modelo = modelo

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        inicio = time.perf_counter()
        resposta = self._cliente.chat.completions.create(
            model=self._modelo,
            messages=[{"role": "user", "content": PROMPT_EXTRACAO + texto_fatura}],
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        conteudo = resposta.choices[0].message.content or ""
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
