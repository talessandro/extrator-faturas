"""Gera o conjunto fixo de 20 faturas sintéticas com gabarito (RN-12)."""

import io
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

SAIDA = Path(__file__).parent / "dataset"
EMISSORES = [
    ("Agua Clara Saneamento Ltda", "12.345.678/0001-95"),
    ("Energia Sul Distribuidora SA", "98.765.432/0001-10"),
    ("Telecom Norte Fibra Ltda", "11.222.333/0001-81"),
    ("Gas Central Comercio Ltda", "44.555.666/0001-72"),
    ("Internet Rapida Provedor ME", "77.888.999/0001-63"),
]
DESCRICOES = [
    "Consumo de energia — referencia jan",
    "Servico de agua e esgoto",
    "Plano de internet 300 Mbps",
    "Consumo de gas canalizado",
    "Assinatura mensal de telefonia",
]


def _linhas(indice: int) -> list[str]:
    emissor, cnpj = EMISSORES[indice % len(EMISSORES)]
    base = date(2026, 1, 1) + timedelta(days=indice * 3)
    emissao = base + timedelta(days=indice % 5)
    vencimento = emissao + timedelta(days=10 + (indice % 7))
    itens = Decimal("100.00") + Decimal(indice * 13) + Decimal("0.45") * (indice % 4)
    total = itens
    return [
        "FATURA SINTETICA",
        f"Emissor: {emissor}",
        f"CNPJ: {cnpj}",
        f"Numero: NF-{indice + 1:04d}",
        f"Emissao: {emissao.isoformat()}",
        f"Vencimento: {vencimento.isoformat()}",
        f"Itens: {DESCRICOES[indice % len(DESCRICOES)]}",
        f"Valor itens: R$ {itens:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
        f"Valor total: R$ {total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
    ]


def _gabarito(indice: int) -> dict[str, str]:
    emissor, cnpj = EMISSORES[indice % len(EMISSORES)]
    base = date(2026, 1, 1) + timedelta(days=indice * 3)
    emissao = base + timedelta(days=indice % 5)
    vencimento = emissao + timedelta(days=10 + (indice % 7))
    itens = Decimal("100.00") + Decimal(indice * 13) + Decimal("0.45") * (indice % 4)
    return {
        "emissor": emissor,
        "cnpj_emissor": cnpj,
        "numero_fatura": f"NF-{indice + 1:04d}",
        "data_emissao": emissao.isoformat(),
        "data_vencimento": vencimento.isoformat(),
        "descricao_itens": DESCRICOES[indice % len(DESCRICOES)],
        "valor_itens": f"{itens:.2f}",
        "valor_total": f"{itens:.2f}",
    }


def _pdf_texto(linhas: list[str]) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    y = 800
    for linha in linhas:
        pdf.drawString(50, y, linha)
        y -= 20
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _pdf_escaneado(linhas: list[str]) -> bytes:
    imagem = Image.new("RGB", (900, 500), "white")
    desenho = ImageDraw.Draw(imagem)
    for i, linha in enumerate(linhas):
        desenho.text((30, 30 + i * 35), linha, fill="black")
    img_buffer = io.BytesIO()
    imagem.save(img_buffer, format="PNG")
    img_buffer.seek(0)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.drawImage(ImageReader(img_buffer), 50, 500, width=450, height=250)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def main() -> None:
    pasta = SAIDA / "faturas"
    pasta.mkdir(parents=True, exist_ok=True)
    gabarito: dict[str, dict[str, str]] = {}
    for indice in range(20):
        escaneada = indice >= 15
        nome = f"{'escaneada' if escaneada else 'texto'}-{indice + 1:02d}.pdf"
        linhas = _linhas(indice)
        conteudo = _pdf_escaneado(linhas) if escaneada else _pdf_texto(linhas)
        (pasta / nome).write_bytes(conteudo)
        gabarito[nome] = _gabarito(indice)
    (SAIDA / "gabarito.json").write_text(json.dumps(gabarito, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(gabarito)} faturas geradas em {pasta}")


if __name__ == "__main__":
    main()
