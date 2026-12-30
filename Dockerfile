FROM python:3.11-slim

WORKDIR /app

# Install minimal runtime libraries needed by OpenCV/Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install lean CPU-only backend dependencies
COPY requirements-backend.txt .
RUN pip install --no-cache-dir -r requirements-backend.txt

# Copy backend code and active model artifacts only
COPY app/ ./app/
COPY utils/ ./utils/
COPY database/ ./database/
COPY model/best_cnn_optimized_v4.keras ./model/best_cnn_optimized_v4.keras
COPY model/class_names_v4.json ./model/class_names_v4.json
COPY model/confidence_config_v4.json ./model/confidence_config_v4.json

# Default port 7860 works for Hugging Face Spaces; Railway/Render override PORT automatically
ENV PORT=7860
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
