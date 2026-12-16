"""API HTTP do extrator de faturas."""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="extrator-faturas")


class Health(BaseModel):
    status: str


@app.get("/health")
def health() -> Health:
    return Health(status="ok")
