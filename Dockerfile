FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RAGNAROK_DATA_DIR=/app/runtime_data

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir \
    httpx requests pydantic numpy cryptography fastapi "uvicorn[standard]" \
    psutil apscheduler watchdog pillow zeroconf pypdf

COPY . .
RUN mkdir -p /app/runtime_data/db /app/runtime_data/data/inbox /app/runtime_data/data/processed /app/runtime_data/data/knowledge /app/logs

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "ragnarok.ui.app:app", "--host", "0.0.0.0", "--port", "8000"]
