import sys
import types
from decimal import Decimal
from typing import Any

import pytest

from extrator_faturas.provedores.claude import ProvedorClaude
from extrator_faturas.provedores.deepseek import ProvedorDeepSeek
from extrator_faturas.provedores.protocol import RespostaInvalida


class _Bloco:
    def __init__(self, texto: str) -> None:
        self.text = texto


class _RespostaClaude:
    def __init__(self, texto: str) -> None:
        self.content = [_Bloco(texto)]


class _Mensagem:
    def __init__(self, texto: str | None) -> None:
        self.content = texto


class _Escolha:
    def __init__(self, texto: str | None) -> None:
        self.message = _Mensagem(texto)


class _RespostaDeepSeek:
    def __init__(self, texto: str | None) -> None:
        self.choices = [_Escolha(texto)]


class _ClienteClaudeFalso:
    def __init__(self, texto: str) -> None:
        self.texto = texto

        def criar(**_: Any) -> _RespostaClaude:
            return _RespostaClaude(self.texto)

        self.messages = types.SimpleNamespace(create=criar)


class _ClienteDeepSeekFalso:
    def __init__(self, texto: str | None) -> None:
        self.texto = texto

        def criar(**_: Any) -> _RespostaDeepSeek:
            return _RespostaDeepSeek(self.texto)

        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=criar))


def _instalar_modulo(
    monkeypatch: pytest.MonkeyPatch, nome: str, atributo: str, valor: object
) -> None:
    modulo = types.ModuleType(nome)
    setattr(modulo, atributo, lambda **_kw: valor)
    monkeypatch.setitem(sys.modules, nome, modulo)


def test_claude_aceita_bloco_markdown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    _instalar_modulo(
        monkeypatch, "anthropic", "Anthropic", _ClienteClaudeFalso('```json\n{"a": 1}\n```')
    )

    resposta = ProvedorClaude("claude-teste").extrair("texto")

    assert resposta.campos == {"a": 1}
    assert resposta.modelo == "claude-teste"


def test_claude_resposta_invalida_levanta_erro_com_metadados(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    _instalar_modulo(monkeypatch, "anthropic", "Anthropic", _ClienteClaudeFalso("nao e json"))

    with pytest.raises(RespostaInvalida) as erro:
        ProvedorClaude("claude-teste").extrair("texto")

    assert erro.value.modelo == "claude-teste"
    assert erro.value.latencia_ms >= 0
    assert erro.value.custo_usd == Decimal("0")


def test_deepseek_aceita_markdown_sem_linguagem(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "teste")
    _instalar_modulo(
        monkeypatch, "openai", "OpenAI", _ClienteDeepSeekFalso('```\n{"b": 2}\n```\nnota')
    )

    resposta = ProvedorDeepSeek("deepseek-teste").extrair("texto")

    assert resposta.campos == {"b": 2}


def test_deepseek_resposta_invalida_levanta_erro_com_metadados(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "teste")
    _instalar_modulo(monkeypatch, "openai", "OpenAI", _ClienteDeepSeekFalso(None))

    with pytest.raises(RespostaInvalida) as erro:
        ProvedorDeepSeek("deepseek-teste").extrair("texto")

    assert erro.value.modelo == "deepseek-teste"
