FROM python:3.12-slim
WORKDIR /app
COPY services/payment/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/shared/ ./shared/
COPY services/payment/app/ ./app/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003", "--workers", "1"]
