"""Adaptador do provedor Claude (Anthropic)."""

import time

from extrator_faturas.provedores.comum import montar_resposta
from extrator_faturas.provedores.protocol import PROMPT_EXTRACAO, RespostaProvedor

MAX_TOKENS = 1024


class ProvedorClaude:
    def __init__(self, modelo: str, chave: str) -> None:
        from anthropic import Anthropic

        self._cliente = Anthropic(api_key=chave, base_url="https://api.anthropic.com")
        self._modelo = modelo

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        inicio = time.perf_counter()
        resposta = self._cliente.messages.create(
            model=self._modelo,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": PROMPT_EXTRACAO + texto_fatura}],
        )
        latencia = int((time.perf_counter() - inicio) * 1000)
        conteudo = "".join(getattr(b, "text", "") for b in resposta.content)
        uso = getattr(resposta, "usage", None)
        return montar_resposta(
            conteudo,
            self._modelo,
            latencia,
            tokens_entrada=int(getattr(uso, "input_tokens", 0) or 0),
            tokens_saida=int(getattr(uso, "output_tokens", 0) or 0),
        )
