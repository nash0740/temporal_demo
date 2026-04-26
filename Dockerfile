FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY order_processing/ order_processing/

ENV TEMPORAL_ADDRESS=temporal:7233

CMD ["python", "-m", "order_processing.worker"]
