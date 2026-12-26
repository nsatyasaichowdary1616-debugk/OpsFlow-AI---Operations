FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN --mount=type=secret,id=ca_bundle if [ -s /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi && pip install --no-cache-dir -r requirements.txt && useradd -m ops && mkdir /app/data && chown ops /app/data
COPY --chown=ops:ops *.py .
COPY --chown=ops:ops migrations migrations
COPY --chown=ops:ops dist dist
USER ops
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8091","--no-access-log"]
