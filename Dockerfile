FROM public.ecr.aws/lambda/python:3.13

# Bibliotecas de sistema exigidas por cv2/onnxruntime (RapidOCR).
RUN microdnf install -y libGL libglib2.0-0 libgomp || \
    yum install -y mesa-libGL glib2 libgomp && \
    yum clean all

WORKDIR /var/task

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev --no-editable && rm -rf /root/.cache

ENV PATH="/var/task/.venv/bin:$PATH" \
    PYTHONPATH="/var/task/src"

CMD ["extrator_faturas.api.lambda_handler.handler"]
