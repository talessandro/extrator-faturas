"""Contrato de provedor de modelo."""

import json
from decimal import Decimal
from typing import Any, Protocol

from pydantic import BaseModel


class RespostaProvedor(BaseModel):
    campos: dict[str, Any]
    modelo: str
    custo_usd: Decimal = Decimal("0")
    latencia_ms: int = 0


class Provedor(Protocol):
    def extrair(self, texto_fatura: str) -> RespostaProvedor: ...


class RespostaInvalida(Exception):
    """O modelo respondeu algo que não é um JSON de campos."""

    def __init__(
        self,
        mensagem: str,
        modelo: str | None = None,
        custo_usd: Decimal = Decimal("0"),
        latencia_ms: int = 0,
    ) -> None:
        super().__init__(mensagem)
        self.modelo = modelo
        self.custo_usd = custo_usd
        self.latencia_ms = latencia_ms


def campos_do_json(conteudo: str) -> dict[str, Any]:
    """Extrai o objeto JSON da resposta: aceita markdown, prosa e texto em volta.

    Rejeita resposta sem JSON e JSON que não seja objeto.
    """
    texto = conteudo.strip()
    if texto.startswith("```"):
        ini = texto.find("\n")
        fim = texto.rfind("```")
        if ini != -1 and fim > ini:
            texto = texto[ini + 1 : fim].strip()
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError:
        posicao = texto.find("{")
        if posicao == -1:
            raise RespostaInvalida("resposta do modelo não é JSON") from None
        try:
            dados, _ = json.JSONDecoder().raw_decode(texto, posicao)
        except json.JSONDecodeError:
            raise RespostaInvalida("resposta do modelo não é JSON") from None
    if not isinstance(dados, dict):
        raise RespostaInvalida("resposta do modelo não é um objeto JSON")
    return dados


PROMPT_EXTRACAO = (
    "Extraia os campos da fatura abaixo e responda apenas com um JSON objeto com as chaves: "
    "emissor, cnpj_emissor, numero_fatura, data_emissao, data_vencimento, descricao_itens, "
    "valor_itens, valor_total. Datas em AAAA-MM-DD e valores numéricos.\n\nFatura:\n"
)
