"""Extração de texto do PDF, com OCR local para escaneados (RN-08)."""

import io
from typing import Protocol

import pypdf
import pypdfium2


class MotorOcr(Protocol):
    def extrair(self, imagem_png: bytes) -> str: ...


class RapidOcr:
    """OCR local com RapidOCR (ONNX, instalável via pip; sem binário do sistema)."""

    def __init__(self) -> None:
        from rapidocr_onnxruntime import RapidOCR

        self._motor = RapidOCR()

    def extrair(self, imagem_png: bytes) -> str:
        resultado, _ = self._motor(imagem_png)
        if not resultado:
            return ""
        return "\n".join(texto for _caixa, texto, _confianca in resultado)


def extrair_texto(pdf_bytes: bytes, ocr: MotorOcr) -> str:
    """Texto do PDF; se vazio, rasteriza as páginas e passa pelo OCR."""
    leitor = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    texto = "\n".join((pagina.extract_text() or "") for pagina in leitor.pages).strip()
    if texto:
        return texto

    documento = pypdfium2.PdfDocument(pdf_bytes)
    try:
        partes = []
        for pagina in documento:
            bitmap = pagina.render(scale=2)
            buffer = io.BytesIO()
            bitmap.to_pil().save(buffer, format="PNG")
            partes.append(ocr.extrair(buffer.getvalue()))
        return "\n".join(partes).strip()
    finally:
        documento.close()
