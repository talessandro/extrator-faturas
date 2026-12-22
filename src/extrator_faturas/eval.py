"""Avaliação de modelos sobre o conjunto fixo de faturas com gabarito (RN-12 a RN-15)."""

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Any

from extrator_faturas.config import obter_chave
from extrator_faturas.dominio.modelos import CamposFatura
from extrator_faturas.provedores.fabrica import criar_provedor
from extrator_faturas.provedores.protocol import Provedor, RespostaInvalida
from extrator_faturas.servicos.extracao_texto import MotorOcr, RapidOcr, extrair_texto
from extrator_faturas.servicos.validacao import validar

PASTA_DATASET = Path(__file__).resolve().parents[2] / "eval" / "dataset"


@dataclass(frozen=True)
class ResultadoFatura:
    arquivo: str
    por_campo: dict[str, bool]
    acerto_total: bool
    custo_usd: Decimal
    latencia_ms: int


def normalizar(campo: str, valor: Any) -> str:
    """Normaliza para comparação: trim, caixa, espaços, data ISO, centavos, CNPJ dígitos."""
    texto = str(valor).strip()
    if campo == "cnpj_emissor":
        return "".join(ch for ch in texto if ch.isdigit())
    if campo.startswith("valor_"):
        limpo = texto.replace("R$", "").replace(" ", "")
        if "," in limpo:
            limpo = limpo.replace(".", "").replace(",", ".")
        try:
            return f"{Decimal(limpo).quantize(Decimal('0.01'))}"
        except InvalidOperation:
            return texto
    if campo.startswith("data_"):
        for formato in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(texto, formato).date().isoformat()
            except ValueError:
                continue
        return texto
    return " ".join(texto.casefold().split())


def comparar(campos: CamposFatura, gabarito: dict[str, Any]) -> dict[str, bool]:
    return comparar_bruto(campos.model_dump(), gabarito)


def comparar_bruto(brutos: dict[str, Any], gabarito: dict[str, Any]) -> dict[str, bool]:
    """Compara campo a campo; campo ausente conta como errado."""
    return {
        campo: campo in brutos and normalizar(campo, brutos[campo]) == normalizar(campo, valor)
        for campo, valor in gabarito.items()
    }


def avaliar_modelo(
    provedor: Provedor,
    faturas: dict[str, bytes],
    gabarito: dict[str, dict[str, Any]],
    ocr: MotorOcr,
) -> list[ResultadoFatura]:
    resultados: list[ResultadoFatura] = []
    for arquivo, pdf in faturas.items():
        texto = extrair_texto(pdf, ocr)
        try:
            resposta = provedor.extrair(texto)
        except RespostaInvalida as exc:
            resultados.append(
                ResultadoFatura(
                    arquivo=arquivo,
                    por_campo={campo: False for campo in gabarito[arquivo]},
                    acerto_total=False,
                    custo_usd=exc.custo_usd,
                    latencia_ms=exc.latencia_ms,
                )
            )
            continue
        except Exception:
            # Erro de transporte/API do SDK: registra a fatura como errada e segue.
            resultados.append(
                ResultadoFatura(
                    arquivo=arquivo,
                    por_campo={campo: False for campo in gabarito[arquivo]},
                    acerto_total=False,
                    custo_usd=Decimal("0"),
                    latencia_ms=0,
                )
            )
            continue
        campos, _erros = validar(resposta.campos)
        if campos is None:
            por_campo = comparar_bruto(resposta.campos, gabarito[arquivo])
            acerto_total = False
        else:
            por_campo = comparar(campos, gabarito[arquivo])
            acerto_total = bool(por_campo) and all(por_campo.values())
        resultados.append(
            ResultadoFatura(
                arquivo=arquivo,
                por_campo=por_campo,
                acerto_total=acerto_total,
                custo_usd=resposta.custo_usd,
                latencia_ms=resposta.latencia_ms,
            )
        )
    return resultados


def formatar_tabela(modelo: str, resultados: list[ResultadoFatura]) -> str:
    """Tabela com acerto por campo/fatura, custo total e latência média (RN-14)."""
    total = len(resultados)
    acertos = sum(r.acerto_total for r in resultados)
    custo = sum((r.custo_usd for r in resultados), Decimal("0"))
    latencia = sum(r.latencia_ms for r in resultados) // total if total else 0
    campos = sorted({campo for r in resultados for campo in r.por_campo})
    linhas = [
        f"modelo: {modelo}",
        f"faturas certas (8/8): {acertos}/{total}",
        f"custo total: US$ {custo}",
        f"latencia media: {latencia} ms",
        "acerto por campo:",
    ]
    for campo in campos:
        certos = sum(r.por_campo.get(campo, False) for r in resultados)
        linhas.append(f"  {campo}: {certos}/{total}")
    falhas = [r for r in resultados if not r.acerto_total]
    linhas.append(f"faturas com falha: {len(falhas)}/{total}")
    for r in falhas:
        errados = [campo for campo, ok in r.por_campo.items() if not ok]
        linhas.append(f"  {r.arquivo}: {', '.join(errados) or 'validacao'}")
    return "\n".join(linhas)


def carregar_dataset(
    pasta: Path = PASTA_DATASET,
) -> tuple[dict[str, bytes], dict[str, dict[str, Any]]]:
    gabarito: dict[str, dict[str, Any]] = json.loads((pasta / "gabarito.json").read_text())
    faturas = {nome: (pasta / "faturas" / nome).read_bytes() for nome in gabarito}
    return faturas, gabarito


@lru_cache
def obter_ocr_padrao() -> MotorOcr:
    return RapidOcr()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eval de modelos sobre as faturas sintéticas")
    parser.add_argument("--provider", choices=["claude", "deepseek"], required=True)
    parser.add_argument("--modelos", required=True, help="lista separada por virgula")
    args = parser.parse_args(argv)

    faturas, gabarito = carregar_dataset()
    chave = obter_chave(args.provider)
    ocr: MotorOcr = obter_ocr_padrao()
    from extrator_faturas.config import PRECOS_POR_MILHAO, ConfiguracaoInvalida

    for modelo in [m.strip() for m in args.modelos.split(",") if m.strip()]:
        if modelo not in PRECOS_POR_MILHAO:
            raise ConfiguracaoInvalida(f"modelo sem preço na tabela: {modelo}")
        provedor = criar_provedor(args.provider, modelo, chave=chave)
        resultados = avaliar_modelo(provedor, faturas, gabarito, ocr)
        print(formatar_tabela(modelo, resultados))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
