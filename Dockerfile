FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends libespeak-ng1 curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/voices && \
    curl -fL \
    https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx \
    -o /app/voices/es_ES-sharvard-medium.onnx && \
    curl -fL \
    https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx.json \
    -o /app/voices/es_ES-sharvard-medium.onnx.json

COPY app.py .

ENV PIPER_MODEL=/app/voices/es_ES-sharvard-medium.onnx
ENV PORT=10000

EXPOSE 10000

CMD ["python", "app.py"]
