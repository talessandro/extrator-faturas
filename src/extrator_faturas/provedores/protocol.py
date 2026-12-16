"""Contrato de provedor de modelo."""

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


PROMPT_EXTRACAO = (
    "Extraia os campos da fatura abaixo e responda apenas com um JSON objeto com as chaves: "
    "emissor, cnpj_emissor, numero_fatura, data_emissao, data_vencimento, descricao_itens, "
    "valor_itens, valor_total. Datas em AAAA-MM-DD e valores numéricos.\n\nFatura:\n"
)
