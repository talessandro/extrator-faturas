from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from extrator_faturas.api.app import app, obter_ocr, obter_par
from extrator_faturas.config import ConfiguracaoInvalida, limpar_cache_settings
from tests.dubles import OcrFake, ProvedorFake
from tests.faturas import gerar_pdf_escaneado, gerar_pdf_texto


@pytest.fixture(autouse=True)
def limpar_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()
    limpar_cache_settings()


def enviar_pdf(pdf: bytes) -> Any:
    cliente = TestClient(app)
    return cliente.post(
        "/extract",
        files={"arquivo": ("fatura.pdf", pdf, "application/pdf")},
    )


def test_extract_devolve_campos_status_custo_e_latencia() -> None:
    app.dependency_overrides[obter_par] = lambda: (
        ProvedorFake("principal"),
        ProvedorFake("reserva"),
    )
    app.dependency_overrides[obter_ocr] = lambda: OcrFake()

    resposta = enviar_pdf(gerar_pdf_texto())

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "ok"
    assert corpo["modelo_usado"] == "principal"
    assert corpo["campos"]["numero_fatura"] == "NF-0001"
    assert corpo["custo_usd"] == "0.01"
    assert corpo["latencia_ms"] == 100


def test_extract_com_pdf_escaneado_usa_ocr() -> None:
    app.dependency_overrides[obter_par] = lambda: (
        ProvedorFake("principal"),
        ProvedorFake("reserva"),
    )
    app.dependency_overrides[obter_ocr] = lambda: OcrFake()

    resposta = enviar_pdf(gerar_pdf_escaneado())

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "ok"


def test_extract_com_flag_invalida_falha_sem_chamar_modelo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "outro")
    limpar_cache_settings()

    resultado = enviar_pdf(gerar_pdf_texto())

    assert resultado.status_code == 500
    assert "configuração inválida" in resultado.json()["detail"]


def test_obter_par_respeita_flag_do_provedor(monkeypatch: pytest.MonkeyPatch) -> None:
    criados: list[tuple[str, str]] = []

    def criar(provedor: str, modelo: str) -> ProvedorFake:
        criados.append((provedor, modelo))
        return ProvedorFake(modelo)

    monkeypatch.setenv("LLM_PROVIDER", "claude")
    monkeypatch.setattr("extrator_faturas.provedores.fabrica.criar_provedor", criar)
    limpar_cache_settings()

    par = obter_par()

    assert [p.modelo for p in par if isinstance(p, ProvedorFake)] == [
        "claude-haiku-5-5",
        "claude-sonnet-5-5",
    ]
    assert all(provedor == "claude" for provedor, _ in criados)


def test_provedor_sem_chave_gera_erro_de_configuracao(monkeypatch: pytest.MonkeyPatch) -> None:
    from extrator_faturas.provedores.fabrica import criar_provedor

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    with pytest.raises(ConfiguracaoInvalida):
        criar_provedor("deepseek", "deepseek-chat")
