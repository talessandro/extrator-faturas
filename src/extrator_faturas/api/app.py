"""Rotas HTTP do extrator de faturas."""

from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel

from extrator_faturas.config import ConfiguracaoInvalida, obter_settings
from extrator_faturas.dominio.modelos import ResultadoExtracao
from extrator_faturas.provedores.fabrica import criar_par
from extrator_faturas.provedores.protocol import Provedor
from extrator_faturas.servicos.extracao_texto import MotorOcr, TesseractOcr
from extrator_faturas.servicos.pipeline import executar

app = FastAPI(title="extrator-faturas")


class Health(BaseModel):
    status: str


def obter_par() -> tuple[Provedor, Provedor]:
    try:
        return criar_par(obter_settings())
    except ConfiguracaoInvalida as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def obter_ocr() -> MotorOcr:
    return TesseractOcr()


@app.get("/health")
def health() -> Health:
    return Health(status="ok")


@app.post("/extract", response_model=ResultadoExtracao)
async def extract(
    arquivo: Annotated[UploadFile, File()],
    par: Annotated[tuple[Provedor, Provedor], Depends(obter_par)],
    ocr: Annotated[MotorOcr, Depends(obter_ocr)],
) -> ResultadoExtracao:
    pdf = await arquivo.read()
    principal, reserva = par
    try:
        return executar(pdf, principal, reserva, ocr)
    except ConfiguracaoInvalida as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
