Saga-demo Docker Compose
=========================

This repository contains a learning-grade Saga demo using FastAPI + Celery + RabbitMQ.

What this compose brings up
- RabbitMQ (management UI available on http://localhost:15672)
- One FastAPI app per service:
  - order_service: http://localhost:8001
  - consumer_service: http://localhost:8002
  - restaurant_service: http://localhost:8003
  - accounting_service: http://localhost:8004
- A Celery worker for each service connected to RabbitMQ

Quick start (Linux/macOS)

1. Build and start everything:

```bash
docker compose up --build
```

2. Try the demo (happy path):

```bash
curl -X POST http://localhost:8001/orders -H 'Content-Type: application/json' -d '{"order_id":"o1","customer":{"customer_id":"c1"},"restaurant_id":"r1","amount":12.3}'
```

3. Simulate a failure (accounting step):

```bash
curl -X POST http://localhost:8001/orders -H 'Content-Type: application/json' -d '{"order_id":"o2","customer":{"customer_id":"c1"},"restaurant_id":"r1","amount":9999.0, "simulate_failure":"accounting"}'
```

Notes
- The demo uses an in-memory saga store inside `order_service`. Restarting the container clears sagas.
- Tasks expect a small message envelope with `payload`. The orchestrator constructs these envelopes.

Next steps
- Add persistence (Redis/Postgres) for saga state
- Add retry policies and durable compensation handling
- Add observability (logs/metrics/tracing)



