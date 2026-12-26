FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m ops && mkdir /app/data && chown ops /app/data
COPY *.py .
COPY migrations migrations
COPY dist dist
USER ops
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8091"]
