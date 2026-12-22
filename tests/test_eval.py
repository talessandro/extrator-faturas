from decimal import Decimal
from typing import Any

import pytest

from extrator_faturas.dominio.modelos import CamposFatura
from extrator_faturas.eval import (
    avaliar_modelo,
    carregar_dataset,
    comparar,
    formatar_tabela,
    normalizar,
)
from extrator_faturas.provedores.protocol import RespostaInvalida, RespostaProvedor
from tests.dubles import CAMPOS_VALIDOS, OcrFake
from tests.faturas import gerar_pdf_texto


class _ProvedorFixo:
    def __init__(self, campos: dict[str, Any] | None, custo: str = "0.01", latencia: int = 100):
        self.campos = campos
        self.custo = Decimal(custo)
        self.latencia = latencia

    def extrair(self, texto_fatura: str) -> RespostaProvedor:
        if self.campos is None:
            raise RespostaInvalida("nao json", modelo="m", latencia_ms=self.latencia)
        return RespostaProvedor(
            campos=dict(self.campos),
            modelo="m",
            custo_usd=self.custo,
            latencia_ms=self.latencia,
        )


def test_normalizar_valores_datas_e_texto() -> None:
    assert normalizar("valor_total", "R$ 1.234,50") == "1234.50"
    assert normalizar("data_emissao", "10/01/2026") == "2026-01-10"
    assert normalizar("emissor", "  Energia  SINTETICA  Ltda ") == "energia sintetica ltda"


def test_comparar_conta_fatura_certa_com_8_de_8() -> None:
    campos = CamposFatura(
        emissor="Energia Sintetica Ltda",
        cnpj_emissor="12345678000195",
        numero_fatura="NF-0001",
        data_emissao="2026-01-10",  # type: ignore[arg-type]
        data_vencimento="2026-02-10",  # type: ignore[arg-type]
        descricao_itens="Consumo de energia",
        valor_itens=Decimal("123.45"),
        valor_total=Decimal("123.45"),
    )

    resultado = comparar(
        campos,
        {
            **CAMPOS_VALIDOS,
            "cnpj_emissor": "12.345.678/0001-95",
            "valor_total": "R$ 123,45",
        },
    )

    assert resultado
    assert all(resultado.values())


def test_comparar_um_campo_errado_derruba_o_acerto_total() -> None:
    campos = CamposFatura(
        emissor="Outro Emissor",
        cnpj_emissor="12345678000195",
        numero_fatura="NF-0001",
        data_emissao="2026-01-10",  # type: ignore[arg-type]
        data_vencimento="2026-02-10",  # type: ignore[arg-type]
        descricao_itens="Consumo de energia",
        valor_itens=Decimal("123.45"),
        valor_total=Decimal("123.45"),
    )

    resultado = comparar(campos, CAMPOS_VALIDOS)

    assert resultado["emissor"] is False
    assert sum(resultado.values()) == 7


def test_avaliar_modelo_formata_tabela() -> None:
    faturas = {"a.pdf": gerar_pdf_texto()}
    gabarito = {"a.pdf": CAMPOS_VALIDOS}
    resultado = avaliar_modelo(_ProvedorFixo(CAMPOS_VALIDOS), faturas, gabarito, OcrFake())

    tabela = formatar_tabela("modelo-x", resultado)

    assert "faturas certas (8/8): 1/1" in tabela
    assert "custo total: US$ 0.01" in tabela
    assert "emissor: 1/1" in tabela
    assert "latencia media: 100 ms" in tabela


def test_avaliar_modelo_com_resposta_invalida_conta_como_erro() -> None:
    faturas = {"a.pdf": gerar_pdf_texto()}
    gabarito = {"a.pdf": CAMPOS_VALIDOS}
    resultado = avaliar_modelo(_ProvedorFixo(None), faturas, gabarito, OcrFake())

    assert resultado[0].acerto_total is False
    assert resultado[0].por_campo == {campo: False for campo in CAMPOS_VALIDOS}


def test_dataset_tem_20_faturas_com_gabarito() -> None:
    faturas, gabarito = carregar_dataset()

    assert len(faturas) == 20
    assert len(gabarito) == 20
    assert sum(nome.startswith("texto-") for nome in faturas) == 15
    assert sum(nome.startswith("escaneada-") for nome in faturas) == 5
    assert all(fatura.startswith(b"%PDF") for fatura in faturas.values())


def test_falha_de_validacao_mantem_acerto_por_campo() -> None:
    from tests.dubles import ProvedorFake
    from tests.faturas import gerar_pdf_texto

    errado = {**CAMPOS_VALIDOS, "valor_total": "999.00"}
    faturas = {"a.pdf": gerar_pdf_texto()}
    resultado = avaliar_modelo(
        ProvedorFake("m", campos=errado), faturas, {"a.pdf": CAMPOS_VALIDOS}, OcrFake()
    )

    assert resultado[0].acerto_total is False
    assert sum(resultado[0].por_campo.values()) == 7
    assert resultado[0].por_campo["valor_total"] is False


def test_resposta_invalida_preserva_custo_e_latencia() -> None:
    class _Invalido(_ProvedorFixo):
        def extrair(self, texto_fatura: str) -> RespostaProvedor:
            raise RespostaInvalida(
                "nao json", modelo="m", custo_usd=Decimal("0.25"), latencia_ms=333
            )

    from tests.faturas import gerar_pdf_texto

    resultado = avaliar_modelo(
        _Invalido(None), {"a.pdf": gerar_pdf_texto()}, {"a.pdf": CAMPOS_VALIDOS}, OcrFake()
    )

    assert resultado[0].custo_usd == Decimal("0.25")
    assert resultado[0].latencia_ms == 333


def test_tabela_lista_faturas_com_falha() -> None:
    class _Falha(_ProvedorFixo):
        pass

    from tests.faturas import gerar_pdf_texto

    errado = {**CAMPOS_VALIDOS, "emissor": "Outro"}
    resultado = avaliar_modelo(
        _Falha(errado), {"a.pdf": gerar_pdf_texto()}, {"a.pdf": CAMPOS_VALIDOS}, OcrFake()
    )

    tabela = formatar_tabela("m", resultado)

    assert "faturas com falha: 1/1" in tabela
    assert "  a.pdf: emissor" in tabela


def test_calcular_custo_usa_precos_por_milhao() -> None:
    from extrator_faturas.config import calcular_custo

    assert calcular_custo("claude-haiku-5-5", 100_000, 100_000) == Decimal("0.06")
    assert calcular_custo("claude-haiku-5-5", 1_000_000, 1_000_000) == Decimal("3.00")
    assert calcular_custo("deepseek-v4-flash", 1_000_000, 0) == Decimal("0.14")
    assert calcular_custo("claude-haiku-5-5", 200_000, 0) == Decimal("0.10")
    with pytest.raises(Exception, match="modelo sem preço"):
        calcular_custo("modelo-desconhecido", 1000, 1000)
