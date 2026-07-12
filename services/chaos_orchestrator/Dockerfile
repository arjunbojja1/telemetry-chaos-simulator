FROM python:3.12-slim
WORKDIR /app
COPY services/chaos_orchestrator/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/shared/ ./shared/
COPY services/chaos_orchestrator/app/ ./app/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004", "--workers", "1"]
