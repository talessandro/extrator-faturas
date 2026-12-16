"""Validação por regra da extração (RN-04, RN-05)."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from extrator_faturas.dominio.modelos import CAMPOS_OBRIGATORIOS, CamposFatura, ErroValidacao

_NUMERO_RE = re.compile(r"^-?\d+(\.\d+)?$")


def _normalizar_dinheiro(valor: Any) -> Decimal | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, (int, float)):
        return Decimal(str(valor))
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if not texto:
        return None
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif not _NUMERO_RE.match(texto):
        return None
    try:
        return Decimal(texto).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def _normalizar_data(valor: Any) -> date | None:
    if isinstance(valor, date):
        return valor
    texto = str(valor or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime

            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def validar(campos_brutos: dict[str, Any]) -> tuple[CamposFatura | None, list[ErroValidacao]]:
    erros: list[ErroValidacao] = []
    valores: dict[str, Any] = {}

    for campo in CAMPOS_OBRIGATORIOS:
        valor = campos_brutos.get(campo)
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            erros.append(ErroValidacao(campo=campo, mensagem="campo obrigatório ausente"))

    cnpj = re.sub(r"\D", "", str(campos_brutos.get("cnpj_emissor") or ""))
    if "cnpj_emissor" not in {e.campo for e in erros} and len(cnpj) != 14:
        erros.append(ErroValidacao(campo="cnpj_emissor", mensagem="CNPJ deve ter 14 dígitos"))

    data_emissao = _normalizar_data(campos_brutos.get("data_emissao"))
    data_vencimento = _normalizar_data(campos_brutos.get("data_vencimento"))
    for campo, data in (
        ("data_emissao", data_emissao),
        ("data_vencimento", data_vencimento),
    ):
        if campo not in {e.campo for e in erros}:
            if data is None:
                erros.append(ErroValidacao(campo=campo, mensagem="data inválida"))
            else:
                valores[campo] = data

    valor_itens = _normalizar_dinheiro(campos_brutos.get("valor_itens"))
    valor_total = _normalizar_dinheiro(campos_brutos.get("valor_total"))
    for campo, valor in (("valor_itens", valor_itens), ("valor_total", valor_total)):
        if campo not in {e.campo for e in erros}:
            if valor is None:
                erros.append(ErroValidacao(campo=campo, mensagem="valor monetário inválido"))
            else:
                valores[campo] = valor

    if data_emissao and data_vencimento and data_vencimento < data_emissao:
        erros.append(
            ErroValidacao(
                campo="data_vencimento",
                mensagem="vencimento anterior à data de emissão",
            )
        )

    if valor_itens is not None and valor_total is not None and valor_total != valor_itens:
        erros.append(
            ErroValidacao(
                campo="valor_total",
                mensagem="valor total difere do valor dos itens",
            )
        )

    if erros:
        return None, erros

    for campo in ("emissor", "numero_fatura", "descricao_itens"):
        valores[campo] = str(campos_brutos[campo]).strip()
    valores["cnpj_emissor"] = cnpj
    return CamposFatura(**valores), []
