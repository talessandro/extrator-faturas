from decimal import Decimal

import pytest

from extrator_faturas.dominio.modelos import Status
from extrator_faturas.provedores.protocol import RespostaInvalida, RespostaProvedor, campos_do_json
from extrator_faturas.servicos.pipeline import executar
from tests.dubles import CAMPOS_VALIDOS, OcrFake, ProvedorFake, ProvedorRespostaInvalida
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
    assert [e.campo for e in resultado.erros] == ["cnpj_emissor", "cnpj_emissor"]
    assert [e.etapa for e in resultado.erros] == ["principal", "reserva"]
    assert resultado.modelo_usado == "reserva"


def test_principal_resposta_invalida_usa_reserva() -> None:
    reserva = ProvedorFake("reserva", custo="0.50", latencia_ms=500)

    resultado = executar(gerar_pdf_texto(), ProvedorRespostaInvalida(), reserva, OcrFake())

    assert resultado.status == Status.OK
    assert resultado.modelo_usado == "reserva"
    assert reserva.chamadas == 1


def test_ambos_resposta_invalida_gera_falha_explicita() -> None:
    resultado = executar(
        gerar_pdf_texto(),
        ProvedorRespostaInvalida(),
        ProvedorRespostaInvalida(),
        OcrFake(),
    )

    assert resultado.status == Status.FALHOU
    assert [e.campo for e in resultado.erros] == ["resposta", "resposta"]


def test_campos_do_json_aceita_bloco_markdown() -> None:
    assert campos_do_json('```json\n{"numero_fatura": "NF-1"}\n```') == {"numero_fatura": "NF-1"}


def test_campos_do_json_aceita_prosa_antes_do_objeto() -> None:
    assert campos_do_json('Segue o JSON:\n{"numero_fatura": "NF-1"}') == {"numero_fatura": "NF-1"}


def test_campos_do_json_rejeita_texto_solto() -> None:
    with pytest.raises(RespostaInvalida):
        campos_do_json("nao e json")


def test_campos_do_json_rejeita_json_que_nao_e_objeto() -> None:
    with pytest.raises(RespostaInvalida):
        campos_do_json("[1, 2]")


def test_resposta_invalida_preserva_custo_latencia_e_modelo() -> None:
    class InvalidoComDados:
        def extrair(self, texto_fatura: str) -> RespostaProvedor:
            raise RespostaInvalida(
                "nao json", modelo="modelo-x", custo_usd=Decimal("0.25"), latencia_ms=333
            )

    resultado = executar(gerar_pdf_texto(), InvalidoComDados(), InvalidoComDados(), OcrFake())

    assert resultado.status == Status.FALHOU
    assert resultado.modelo_usado == "modelo-x"
    assert resultado.custo_usd == Decimal("0.50")
    assert resultado.latencia_ms == 666
