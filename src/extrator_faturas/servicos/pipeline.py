"""Pipeline de extração: PDF → texto → principal → validação → reserva (RN-03 a RN-07)."""

from decimal import Decimal

from extrator_faturas.dominio.modelos import ResultadoExtracao, Status
from extrator_faturas.provedores.protocol import Provedor
from extrator_faturas.servicos.extracao_texto import MotorOcr, extrair_texto
from extrator_faturas.servicos.validacao import validar


def executar(
    pdf_bytes: bytes,
    principal: Provedor,
    reserva: Provedor,
    ocr: MotorOcr,
) -> ResultadoExtracao:
    texto = extrair_texto(pdf_bytes, ocr)

    custo = Decimal("0")
    latencia = 0

    primeira = principal.extrair(texto)
    custo += primeira.custo_usd
    latencia += primeira.latencia_ms
    campos, erros = validar(primeira.campos)
    if campos is not None:
        return ResultadoExtracao(
            campos=campos,
            status=Status.OK,
            modelo_usado=primeira.modelo,
            custo_usd=custo,
            latencia_ms=latencia,
        )

    segunda = reserva.extrair(texto)
    custo += segunda.custo_usd
    latencia += segunda.latencia_ms
    campos, erros = validar(segunda.campos)
    if campos is not None:
        return ResultadoExtracao(
            campos=campos,
            status=Status.OK,
            modelo_usado=segunda.modelo,
            custo_usd=custo,
            latencia_ms=latencia,
        )

    return ResultadoExtracao(
        campos=None,
        status=Status.FALHOU,
        modelo_usado=segunda.modelo,
        custo_usd=custo,
        latencia_ms=latencia,
        erros=erros,
    )
