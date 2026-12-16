from fastapi.testclient import TestClient

from extrator_faturas.api.app import app


def test_health_responde_200_com_status_ok() -> None:
    resposta = TestClient(app).get("/health")

    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
