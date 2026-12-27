FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m runner
COPY accounts.py engine.py main.py ./
USER runner
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8000"]
