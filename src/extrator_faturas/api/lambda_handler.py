"""Handler da AWS Lambda (Mangum) para a API FastAPI."""

from mangum import Mangum

from extrator_faturas.api.app import app

handler = Mangum(app)
