"""Modelos do domínio de faturas."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Status(StrEnum):
    OK = "ok"
    FALHOU = "falhou"


class CamposFatura(BaseModel):
    """Os 8 campos obrigatórios de uma fatura (RN-01)."""

    model_config = ConfigDict(frozen=True)

    emissor: str
    cnpj_emissor: str
    numero_fatura: str
    data_emissao: date
    data_vencimento: date
    descricao_itens: str
    valor_itens: Decimal
    valor_total: Decimal


CAMPOS_OBRIGATORIOS: tuple[str, ...] = tuple(CamposFatura.model_fields)


class ErroValidacao(BaseModel):
    model_config = ConfigDict(frozen=True)

    campo: str
    mensagem: str
    etapa: Literal["principal", "reserva"] | None = None


class ExtracaoBruta(BaseModel):
    """Saída crua do modelo, antes da validação."""

    campos: dict[str, Any]


class ResultadoExtracao(BaseModel):
    campos: CamposFatura | None = None
    status: Status
    modelo_usado: str | None = None
    custo_usd: Decimal = Field(default=Decimal("0"))
    latencia_ms: int = 0
    erros: list[ErroValidacao] = Field(default_factory=list)
