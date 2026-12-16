"""Geração de faturas sintéticas em PDF (texto e escaneada)."""

import io

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

LINHAS_FATURA = [
    "Fatura Sintetica",
    "Emissor: Energia Sintetica Ltda",
    "CNPJ: 12.345.678/0001-95",
    "Numero: NF-0001",
    "Emissao: 2026-01-10",
    "Vencimento: 2026-02-10",
    "Itens: Consumo de energia",
    "Valor itens: R$ 123,45",
    "Valor total: R$ 123,45",
]


def gerar_pdf_texto(linhas: list[str] = LINHAS_FATURA) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    y = 800
    for linha in linhas:
        pdf.drawString(50, y, linha)
        y -= 20
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def gerar_pdf_escaneado(linhas: list[str] = LINHAS_FATURA) -> bytes:
    imagem = Image.new("RGB", (900, 500), "white")
    desenho = ImageDraw.Draw(imagem)
    for i, linha in enumerate(linhas):
        desenho.text((30, 30 + i * 35), linha, fill="black")
    buffer_img = io.BytesIO()
    imagem.save(buffer_img, format="PNG")
    buffer_img.seek(0)

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.drawImage(ImageReader(buffer_img), 50, 500, width=450, height=250)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
