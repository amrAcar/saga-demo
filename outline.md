## Saga Pattern microservices demo — Outline

This repository is a learning-grade implementation of the Saga pattern using FastAPI + Celery + RabbitMQ (or Redis as an alternative broker).

Goals
- Provide four services as separate directories under the workspace root:
  - `order_service` (the orchestrator)
  - `restaurant_service` (ticket creation)
  - `consumer_service` (customer verification)
  - `accounting_service` (payment/transaction logging)
- A `common/` package for shared message schemas and utilities.
- Show a working Saga orchestration where the `order_service` starts a Saga and calls async tasks on the other services; on failure, compensations run.

Folder layout (high level)

- `common/`
  - Shared pydantic schemas for messages (e.g. OrderRequest, StepResult, CompensationRequest)
  - Shared Celery configuration helpers (broker URL loader) and small utilities (logging helper)

- `order_service/`
  - FastAPI app that exposes the Saga entry endpoint (e.g. POST /orders)
  - A Celery app instance used to send tasks to other services
  - Saga orchestrator code that sequences steps (call consumer -> call restaurant -> call accounting), tracks results, and triggers compensations on partial failures
  - Lightweight in-memory store for Saga state (learning-grade; later can be swapped for Redis/Postgres)

- `consumer_service/`
  - FastAPI app exposing status or test endpoints
  - Celery worker task that verifies customer info. Returns success or failure.
  - Optional compensation task (e.g. revert any reserved identity changes) — for this demo we will provide a stub compensation for learning.

- `restaurant_service/`
  - FastAPI app + Celery task that "creates a ticket" (reserves a table/order) and returns a reservation id
  - Compensation task to cancel the reservation

- `accounting_service/`
  - FastAPI app + Celery task that "charges" or logs a transaction
  - Compensation task to rollback the charge (simulated)

Saga flow (happy path)
1. Client POST /orders to `order_service` with order request data.
2. `order_service` creates a Saga instance and calls `consumer_service.verify_customer` via a Celery task (apply_async).
3. `consumer_service` verifies and returns success. Orchestrator receives result (we'll model synchronous waiting through Celery result/inspection for simplicity).
4. Orchestrator calls `restaurant_service.create_ticket` via Celery task. On success, it stores reservation id in Saga state.
5. Orchestrator calls `accounting_service.charge` via Celery task. On success, Saga completes and returns overall success to the client.

Failure/compensation flow example
- If `accounting_service.charge` fails after the restaurant reservation succeeded, the orchestrator will:
  - Trigger `restaurant_service.cancel_reservation` (compensation)
  - Trigger `consumer_service.revert_verification` if applicable (stubbed)
  - Mark Saga as failed and return failure details

Design choices & simplifications
- Broker: RabbitMQ recommended. Redis is acceptable as a single-process learning alternative.
- Persistence: Saga state will be in-memory (dict) for simplicity. This is *not* production-grade but keeps the demo easy to run. We will document how to swap to Redis/Postgres later.
- Communication: We'll use Celery tasks for cross-service async calls. The orchestrator will wait on Celery AsyncResult.get(timeout=...) to keep the example simple and readable.
- Error handling: We'll simulate both success and failure outcomes with deterministic toggles (e.g., request flags) to demonstrate compensation.

What I will create next (after you confirm)
1. Baseline service skeletons for each service:
   - `main.py` FastAPI app
   - `tasks.py` Celery tasks for each service
   - `celery_app.py` small helper that configures Celery per-service
   - `schemas.py` where service-specific pydantic models import shared models from `common/`
2. A working example in `order_service` that starts a Saga and runs through happy path and a failure path (with compensation)
3. Small run instructions (how to run RabbitMQ quickly, how to start workers and apps)

References used to design the learning demo
- Medium article: "Implementing the Saga Pattern in Python" (inspiration for orchestration approach and educational structure)
- GitHub repo: `absent1706/saga-framework` — used as a conceptual reference for message sequencing and compensation patterns (we will not copy code; this demo is original but inspired by the repo structure).

Next: confirm you want me to generate the service skeletons and orchestrator code. After you confirm, I will create the FastAPI and Celery files step-by-step (one service at a time), explain each file before and after creating it, and run quick local checks where possible.

Notes for later containerization
- We'll provide a `docker-compose.yml` that brings up RabbitMQ, four services (each with a web and worker process) and optionally Flower for Celery monitoring.
- We'll add environment-based config for broker URL to simplify switching between Redis and RabbitMQ.

That's it for the outline — confirm and I'll start generating code for `common/` and `order_service` skeleton next.