from decimal import Decimal

from extrator_faturas.dominio.modelos import Status
from extrator_faturas.servicos.pipeline import executar
from tests.dubles import CAMPOS_VALIDOS, OcrFake, ProvedorFake
from tests.faturas import gerar_pdf_texto


def test_principal_valido_nao_chama_reserva() -> None:
    principal = ProvedorFake("principal", custo="0.01", latencia_ms=100)
    reserva = ProvedorFake("reserva", custo="0.50", latencia_ms=500)

    resultado = executar(gerar_pdf_texto(), principal, reserva, OcrFake())

    assert resultado.status == Status.OK
    assert resultado.modelo_usado == "principal"
    assert reserva.chamadas == 0
    assert resultado.custo_usd == Decimal("0.01")
    assert resultado.latencia_ms == 100


def test_principal_invalido_usa_reserva() -> None:
    invalidos = {**CAMPOS_VALIDOS, "valor_total": "1.00"}
    principal = ProvedorFake("principal", campos=invalidos, custo="0.01", latencia_ms=100)
    reserva = ProvedorFake("reserva", custo="0.50", latencia_ms=500)

    resultado = executar(gerar_pdf_texto(), principal, reserva, OcrFake())

    assert resultado.status == Status.OK
    assert resultado.modelo_usado == "reserva"
    assert reserva.chamadas == 1
    assert resultado.custo_usd == Decimal("0.51")
    assert resultado.latencia_ms == 600


def test_reserva_invalido_gera_falha_explicita() -> None:
    invalidos = {**CAMPOS_VALIDOS, "cnpj_emissor": "123"}
    principal = ProvedorFake("principal", campos=invalidos)
    reserva = ProvedorFake("reserva", campos=invalidos)

    resultado = executar(gerar_pdf_texto(), principal, reserva, OcrFake())

    assert resultado.status == Status.FALHOU
    assert resultado.campos is None
    assert [e.campo for e in resultado.erros] == ["cnpj_emissor"]
    assert resultado.modelo_usado == "reserva"
