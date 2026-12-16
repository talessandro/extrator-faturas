"""Repositório em memória (v1); DynamoDB entra na fase 3."""

from typing import Protocol

from extrator_faturas.dominio.modelos import ResultadoExtracao


class ResultadoRepositorio(Protocol):
    def salvar(self, documento_id: str, resultado: ResultadoExtracao) -> None: ...
    def obter(self, documento_id: str) -> ResultadoExtracao | None: ...


class RepositorioEmMemoria:
    def __init__(self) -> None:
        self._itens: dict[str, ResultadoExtracao] = {}

    def salvar(self, documento_id: str, resultado: ResultadoExtracao) -> None:
        self._itens[documento_id] = resultado

    def obter(self, documento_id: str) -> ResultadoExtracao | None:
        return self._itens.get(documento_id)
