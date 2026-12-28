FROM public.ecr.aws/lambda/python:3.13

# Bibliotecas de sistema exigidas por cv2/onnxruntime (RapidOCR) no Amazon Linux 2023.
RUN microdnf install -y mesa-libGL glib2 libgomp && microdnf clean all

WORKDIR /var/task

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install --no-cache-dir uv && uv export --frozen --no-dev --no-hashes --no-emit-project -o requirements.txt && uv pip install --system --no-cache-dir -r requirements.txt && uv pip install --system --no-cache-dir --no-deps . && rm -rf /root/.cache requirements.txt

CMD ["extrator_faturas.api.lambda_handler.handler"]
