from extrator_faturas.servicos.extracao_texto import OcrDeTexto, extrair_texto
from tests.dubles import OcrFake
from tests.faturas import gerar_pdf_escaneado, gerar_pdf_texto


def test_pdf_com_texto_nao_chama_ocr() -> None:
    texto = extrair_texto(gerar_pdf_texto(), OcrDeTexto())

    assert "Energia Sintetica Ltda" in texto
    assert "NF-0001" in texto


def test_pdf_escaneado_passa_pelo_ocr() -> None:
    ocr = OcrFake(texto="texto via ocr")

    texto = extrair_texto(gerar_pdf_escaneado(), ocr)

    assert texto == "texto via ocr"
    assert ocr.chamadas == 1
