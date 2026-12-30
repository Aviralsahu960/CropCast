# CropCast Backend Dockerfile (compatible with Hugging Face Spaces Docker & Render free tiers)
FROM python:3.12-slim

WORKDIR /app

# OpenCV headless runtime libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

COPY app ./app
COPY scripts ./scripts

# Default port 7860 works seamlessly on Hugging Face Spaces; override PORT on Render/other hosts.
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
