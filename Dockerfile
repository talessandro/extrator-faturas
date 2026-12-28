FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /var/task

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev && rm -rf /root/.cache

ENV PATH="/var/task/.venv/bin:$PATH" \
    PYTHONPATH="/var/task/src"

CMD ["uvicorn", "extrator_faturas.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
