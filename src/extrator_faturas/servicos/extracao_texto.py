"""Extração de texto do PDF, com OCR local para escaneados (RN-08)."""

import io
from typing import Protocol

import pypdf
import pypdfium2


class MotorOcr(Protocol):
    def extrair(self, imagem_png: bytes) -> str: ...


class OcrDeTexto:
    """Dublê de OCR para quando o PDF já tem texto."""

    def extrair(self, imagem_png: bytes) -> str:
        raise RuntimeError("OCR não deveria ser chamado para PDF com texto")


class TesseractOcr:
    """OCR local com tesseract (requer o binário instalado)."""

    def extrair(self, imagem_png: bytes) -> str:
        import pytesseract
        from PIL import Image

        return str(pytesseract.image_to_string(Image.open(io.BytesIO(imagem_png)), lang="por"))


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
