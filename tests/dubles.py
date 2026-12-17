"""Dublês de provedor e de OCR."""

from decimal import Decimal
from typing import Any

from extrator_faturas.provedores.protocol import RespostaInvalida, RespostaProvedor

CAMPOS_VALIDOS: dict[str, Any] = {
    "emissor": "Energia Sintetica Ltda",
    "cnpj_emissor": "12.345.678/0001-95",
    "numero_fatura": "NF-0001",
    "data_emissao": "2026-01-10",
    "data_vencimento": "2026-02-10",
    "descricao_itens": "Consumo de energia",
    "valor_itens": "123.45",
    "valor_total": "123.45",
}


class ProvedorFake:
    def __init__(
        self,
        modelo: str,
        campos: dict[str, Any] | None = None,
        custo: str = "0.01",
        latencia_ms: int = 100,
    ) -> None:
        self.modelo = modelo
        self.campos = CAMPOS_VALIDOS if campos is None else campos
        self.custo = Decimal(custo)
        self.latencia_ms = latencia_ms
        self.chamadas = 0

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        self.chamadas += 1
        return RespostaProvedor(
            campos=dict(self.campos),
            modelo=self.modelo,
            custo_usd=self.custo,
            latencia_ms=self.latencia_ms,
        )


class OcrFake:
    def __init__(self, texto: str = "fatura escaneada") -> None:
        self.texto = texto
        self.chamadas = 0

    def extrair(self, imagem_png: bytes) -> str:
        self.chamadas += 1
        return self.texto


class ProvedorRespostaInvalida:
    modelo = "invalido"

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        raise RespostaInvalida("resposta do modelo não é JSON")


class OcrDeTexto:
    """Dublê de OCR para quando o PDF já tem texto."""

    def extrair(self, imagem_png: bytes) -> str:
        raise RuntimeError("OCR não deveria ser chamado para PDF com texto")
