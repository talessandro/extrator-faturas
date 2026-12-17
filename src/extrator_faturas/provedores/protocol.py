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


def campos_do_json(conteudo: str) -> dict[str, Any]:
    """Extrai o objeto JSON da resposta, tolerando bloco de código markdown."""
    texto = conteudo.strip()
    if texto.startswith("```"):
        texto = texto.strip("`")
        texto = texto.split("\n", 1)[1] if "\n" in texto else texto
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as exc:
        raise RespostaInvalida("resposta do modelo não é JSON") from exc
    if not isinstance(dados, dict):
        raise RespostaInvalida("resposta do modelo não é um objeto JSON")
    return dados


PROMPT_EXTRACAO = (
    "Extraia os campos da fatura abaixo e responda apenas com um JSON objeto com as chaves: "
    "emissor, cnpj_emissor, numero_fatura, data_emissao, data_vencimento, descricao_itens, "
    "valor_itens, valor_total. Datas em AAAA-MM-DD e valores numéricos.\n\nFatura:\n"
)
