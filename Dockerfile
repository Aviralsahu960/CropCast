# CropCast Lightweight Backend + ONNX ML Dockerfile (Render Free 512 MB RAM & local Docker)
FROM python:3.12-slim

WORKDIR /app

# OpenCV headless runtime libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install lightweight CPU dependencies (onnxruntime instead of full PyTorch)
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code and lightweight exported ONNX models
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY backend/models ./models

# Default port 10000 works cleanly with Render; override PORT anywhere else
ENV PORT=10000
EXPOSE 10000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
