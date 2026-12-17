from types import SimpleNamespace

import pytest

from extrator_faturas.bridge import REVIEW_INSTRUCTION, enviar_revisao


class ClienteFake:
    def __init__(self) -> None:
        self.chamadas: list[dict[str, object]] = []
        self.messages = self

    def create(self, **kwargs: object) -> SimpleNamespace:
        self.chamadas.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(text="resposta do Claude")])


def test_enviar_revisao_usa_cliente_injetado() -> None:
    cliente = ClienteFake()

    resposta = enviar_revisao(
        "O fallback não trata JSON inválido.",
        modelo="modelo-teste",
        chave="chave-teste",
        cliente=cliente,
    )

    assert resposta == "resposta do Claude"
    assert cliente.chamadas[0]["model"] == "modelo-teste"
    assert cliente.chamadas[0]["max_tokens"] == 4096
    mensagem = cliente.chamadas[0]["messages"]
    assert isinstance(mensagem, list)
    assert REVIEW_INSTRUCTION in str(mensagem[0]["content"])


@pytest.mark.parametrize(
    ("revisao", "modelo", "chave"),
    [("", "modelo", "chave"), ("revisão", "", "chave"), ("revisão", "modelo", "")],
)
def test_enviar_revisao_rejeita_configuracao_vazia(revisao: str, modelo: str, chave: str) -> None:
    with pytest.raises(ValueError):
        enviar_revisao(revisao, modelo=modelo, chave=chave, cliente=ClienteFake())
