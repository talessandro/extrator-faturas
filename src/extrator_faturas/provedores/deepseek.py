"""Adaptador do provedor DeepSeek (API compatível com OpenAI)."""

import time

from extrator_faturas.provedores.comum import montar_resposta
from extrator_faturas.provedores.protocol import PROMPT_EXTRACAO, RespostaProvedor


class ProvedorDeepSeek:
    def __init__(self, modelo: str, chave: str) -> None:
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
        return montar_resposta(conteudo, self._modelo, latencia)
