from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from extrator_faturas.api.app import app, obter_ocr, obter_par
from extrator_faturas.config import ConfiguracaoInvalida, ProvedorNome, limpar_cache_settings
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


@pytest.mark.parametrize(
    ("provedor", "variavel"),
    [("claude", "ANTHROPIC_API_KEY"), ("deepseek", "DEEPSEEK_API_KEY")],
)
def test_provedor_sem_chave_gera_erro_de_configuracao(
    monkeypatch: pytest.MonkeyPatch, provedor: ProvedorNome, variavel: str
) -> None:
    from extrator_faturas.provedores.fabrica import criar_provedor

    monkeypatch.delenv(variavel, raising=False)
    with pytest.raises(ConfiguracaoInvalida, match=variavel):
        criar_provedor(provedor, "modelo")


def test_llm_provider_ausente_falha_com_erro_de_configuracao(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    limpar_cache_settings()

    resultado = enviar_pdf(gerar_pdf_texto())

    assert resultado.status_code == 500
    assert resultado.json()["detail"] == "configuração inválida: llm_provider"


@pytest.mark.parametrize(
    ("provedor", "padrao_principal", "padrao_reserva"),
    [
        ("claude", "claude-haiku-5-5", "claude-sonnet-5-5"),
        ("deepseek", "deepseek-v4-flash", "deepseek-v4-pro"),
    ],
)
def test_flag_cria_par_do_provedor_escolhido(
    monkeypatch: pytest.MonkeyPatch,
    provedor: str,
    padrao_principal: str,
    padrao_reserva: str,
) -> None:
    criados: list[tuple[str, str]] = []

    def criar(nome: str, modelo: str) -> ProvedorFake:
        criados.append((nome, modelo))
        return ProvedorFake(modelo)

    monkeypatch.setenv("LLM_PROVIDER", provedor)
    monkeypatch.delenv("LLM_PRIMARY_MODEL", raising=False)
    monkeypatch.delenv("LLM_FALLBACK_MODEL", raising=False)
    monkeypatch.setattr("extrator_faturas.provedores.fabrica.criar_provedor", criar)
    limpar_cache_settings()

    par = obter_par()

    assert criados == [(provedor, padrao_principal), (provedor, padrao_reserva)]
    assert len(par) == 2


def test_modelos_principal_e_reserva_vem_do_ambiente(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    criados: list[tuple[str, str]] = []

    def criar(nome: str, modelo: str) -> ProvedorFake:
        criados.append((nome, modelo))
        return ProvedorFake(modelo)

    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_PRIMARY_MODEL", "modelo-barato-x")
    monkeypatch.setenv("LLM_FALLBACK_MODEL", "modelo-forte-y")
    monkeypatch.setattr("extrator_faturas.provedores.fabrica.criar_provedor", criar)
    limpar_cache_settings()

    obter_par()

    assert criados == [("deepseek", "modelo-barato-x"), ("deepseek", "modelo-forte-y")]


def test_provedor_desconhecido_gera_erro_de_configuracao() -> None:
    from typing import cast

    from extrator_faturas.config import ProvedorNome, obter_chave
    from extrator_faturas.provedores.fabrica import criar_provedor

    desconhecido = cast(ProvedorNome, "outro")
    with pytest.raises(ConfiguracaoInvalida, match="provedor desconhecido"):
        criar_provedor(desconhecido, "modelo")
    with pytest.raises(ConfiguracaoInvalida, match="provedor desconhecido"):
        obter_chave(desconhecido)


def test_obter_chave_usa_ssm_quando_env_ausente(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    import types

    from extrator_faturas.config import obter_chave

    class _Ssm:
        def __init__(self) -> None:
            self.chamada: dict[str, object] = {}

        def get_parameter(self, **kwargs: object) -> dict[str, object]:
            self.chamada = kwargs
            return {"Parameter": {"Value": "chave-do-ssm"}}

    ssm = _Ssm()
    modulo = types.ModuleType("boto3")
    modulo.client = lambda *a, **k: ssm  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "boto3", modulo)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("SSM_PARAM_ANTHROPIC_API_KEY", "/extrator-faturas/anthropic-api-key")
    monkeypatch.setenv("AWS_REGION", "us-east-2")

    assert obter_chave("claude") == "chave-do-ssm"
    assert ssm.chamada["Name"] == "/extrator-faturas/anthropic-api-key"
    assert ssm.chamada["WithDecryption"] is True


def test_ler_ssm_erro_vira_configuracao_invalida(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys
    import types

    from extrator_faturas.config import _ler_ssm, limpar_cache_settings

    class _Erro(Exception):
        pass

    class _Cliente:
        def get_parameter(self, **_: object) -> dict[str, object]:
            raise _Erro("AccessDenied detalhe-da-aws")

    modulo = types.ModuleType("boto3")
    modulo.client = lambda *a, **k: _Cliente()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "boto3", modulo)
    botocore = types.ModuleType("botocore")
    exc_mod = types.ModuleType("botocore.exceptions")
    exc_mod.ClientError = _Erro  # type: ignore[attr-defined]
    botocore.exceptions = exc_mod  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "botocore", botocore)
    monkeypatch.setitem(sys.modules, "botocore.exceptions", exc_mod)
    limpar_cache_settings()

    with pytest.raises(ConfiguracaoInvalida) as erro:
        _ler_ssm("/extrator-faturas/anthropic-api-key")

    assert "detalhe-da-aws" not in str(erro.value)


def test_lambda_handler_e_chamavel() -> None:
    from extrator_faturas.api.lambda_handler import handler

    assert callable(handler)


def test_lambda_handler_responde_health() -> None:
    from extrator_faturas.api.lambda_handler import handler

    resposta = handler(
        {
            "version": "2.0",
            "routeKey": "GET /health",
            "rawPath": "/health",
            "rawQueryString": "",
            "headers": {},
            "requestContext": {
                "http": {
                    "method": "GET",
                    "path": "/health",
                    "sourceIp": "127.0.0.1",
                    "userAgent": "teste",
                },
                "domainName": "teste",
                "stage": "$default",
            },
        },
        None,  # type: ignore[arg-type]
    )

    assert resposta["statusCode"] == 200
