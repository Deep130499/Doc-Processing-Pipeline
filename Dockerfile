# Dockerfile
# Multi-stage build: keeps the final image lean

# ---- Build stage ----
FROM python:3.11-slim AS builder

WORKDIR /app

# Install dependencies into a virtual env so we can copy them cleanly
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ---- Runtime stage ----
FROM python:3.11-slim

WORKDIR /app

# Copy venv from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application source
COPY . .

# Environment defaults (override at runtime or in docker-compose)
ENV DB_PATH=/data/invoices.db
ENV FLASK_PORT=5000
ENV SBERT_MODEL=all-MiniLM-L6-v2

# Create data directory for the SQLite file
RUN mkdir -p /data

# Expose both API ports
EXPOSE 8000 5000

# Default command: run FastAPI
# Override in docker-compose to run Flask on a separate container
CMD ["uvicorn", "api.fastapi_app:app", "--host", "0.0.0.0", "--port", "8000"]
