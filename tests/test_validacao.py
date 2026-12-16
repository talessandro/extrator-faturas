from decimal import Decimal

from extrator_faturas.servicos.validacao import validar
from tests.dubles import CAMPOS_VALIDOS


def campos_com(**mudancas: object) -> dict[str, object]:
    return {**CAMPOS_VALIDOS, **mudancas}


def test_campos_validos_passam_e_sao_normalizados() -> None:
    campos, erros = validar(campos_com())

    assert erros == []
    assert campos is not None
    assert campos.cnpj_emissor == "12345678000195"
    assert campos.valor_total == Decimal("123.45")


def test_campo_obrigatorio_ausente_gera_erro() -> None:
    dados = campos_com()
    del dados["numero_fatura"]

    campos, erros = validar(dados)

    assert campos is None
    assert any(e.campo == "numero_fatura" for e in erros)


def test_cnpj_invalido_gera_erro() -> None:
    campos, erros = validar(campos_com(cnpj_emissor="123"))

    assert campos is None
    assert any(e.campo == "cnpj_emissor" for e in erros)


def test_vencimento_antes_da_emissao_gera_erro() -> None:
    campos, erros = validar(campos_com(data_vencimento="2026-01-01"))

    assert campos is None
    assert any(e.campo == "data_vencimento" for e in erros)


def test_valor_total_diferente_dos_itens_gera_erro() -> None:
    campos, erros = validar(campos_com(valor_total="R$ 999,00"))

    assert campos is None
    assert any(e.campo == "valor_total" for e in erros)


def test_valor_monetario_invalido_gera_erro() -> None:
    campos, erros = validar(campos_com(valor_itens="abc", valor_total="abc"))

    assert campos is None
    assert {e.campo for e in erros} == {"valor_itens", "valor_total"}
