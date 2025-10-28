FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# install system deps (if needed) and python deps
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# copy code for all services and common package (keeps single build context)
COPY common /app/common
COPY order_service /app/order_service
COPY consumer_service /app/consumer_service
COPY restaurant_service /app/restaurant_service
COPY accounting_service /app/accounting_service

ENV BROKER_URL=amqp://guest:guest@rabbitmq//
ENV CELERY_RESULT_BACKEND=rpc://

WORKDIR /app

CMD ["/bin/sh", "-c", "uvicorn order_service.main:app --host 0.0.0.0 --port 8001"]
