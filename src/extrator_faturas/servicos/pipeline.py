"""Pipeline de extração: PDF → texto → principal → validação → reserva (RN-03 a RN-07)."""

from decimal import Decimal
from typing import Literal

from extrator_faturas.dominio.modelos import (
    CamposFatura,
    ErroValidacao,
    ResultadoExtracao,
    Status,
)
from extrator_faturas.provedores.protocol import Provedor, RespostaInvalida
from extrator_faturas.servicos.extracao_texto import MotorOcr, extrair_texto
from extrator_faturas.servicos.validacao import validar


def _validar_provedor(
    provedor: Provedor, texto: str
) -> tuple[CamposFatura | None, list[ErroValidacao], str | None, Decimal, int]:
    try:
        resposta = provedor.extrair(texto)
    except RespostaInvalida as exc:
        return (
            None,
            [ErroValidacao(campo="resposta", mensagem=str(exc))],
            exc.modelo,
            exc.custo_usd,
            exc.latencia_ms,
        )
    campos, erros = validar(resposta.campos)
    return campos, erros, resposta.modelo, resposta.custo_usd, resposta.latencia_ms


def executar(
    pdf_bytes: bytes,
    principal: Provedor,
    reserva: Provedor,
    ocr: MotorOcr,
) -> ResultadoExtracao:
    texto = extrair_texto(pdf_bytes, ocr)

    custo = Decimal("0")
    latencia = 0
    erros: list[ErroValidacao] = []
    modelo_usado: str | None = None

    etapas: tuple[tuple[Literal["principal", "reserva"], Provedor], ...] = (
        ("principal", principal),
        ("reserva", reserva),
    )
    for etapa, provedor in etapas:
        campos, erros_etapa, modelo, custo_etapa, latencia_etapa = _validar_provedor(
            provedor, texto
        )
        erros_etapa = [erro.model_copy(update={"etapa": etapa}) for erro in erros_etapa]
        custo += custo_etapa
        latencia += latencia_etapa
        modelo_usado = modelo if modelo is not None else modelo_usado
        erros.extend(erros_etapa)
        if campos is not None:
            return ResultadoExtracao(
                campos=campos,
                status=Status.OK,
                modelo_usado=modelo,
                custo_usd=custo,
                latencia_ms=latencia,
            )

    return ResultadoExtracao(
        campos=None,
        status=Status.FALHOU,
        modelo_usado=modelo_usado,
        custo_usd=custo,
        latencia_ms=latencia,
        erros=erros,
    )
