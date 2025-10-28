# Saga Microservices Demo

A learning-grade implementation of the Saga pattern using FastAPI, Celery, and RabbitMQ.

## Architecture Overview

This demo implements a **Create-Order Saga** with four microservices:
- **Order Service** - Orchestrator + order management
- **Consumer Service** - Customer verification
- **Restaurant Service** - Kitchen/ticket management  
- **Accounting Service** - Payment processing

## The 8-Step Create-Order Saga Workflow

The saga follows this exact sequence (mapped to code locations in `order_service/orchestrator.py`):

### Step 1: Send Verify Consumer Command
**Lines 148-152** in `start_saga()`:
```python
a = self.celery.send_task(
    "consumer_service.verify_customer",
    args=[env],
    headers={"saga_id": saga_id, "message_type": "command:verify_customer"},
)
```

### Step 2: Receive Consumer Verified Reply
**Line 153** - Orchestrator blocks until reply:
```python
customer_result = a.get(timeout=timeout)  # BLOCKS until consumer replies
```

### Step 3: Send Create Ticket Command
**Lines 161-165** - Only executes after Step 2 completes:
```python
b = self.celery.send_task(
    "restaurant_service.create_ticket",
    args=[env],
    headers={"saga_id": saga_id, "message_type": "command:create_reservation"},
)
```

### Step 4: Receive Ticket Created Reply
**Line 167** - Orchestrator blocks until reply:
```python
ticket_result = b.get(timeout=timeout)  # BLOCKS until restaurant replies
```

### Step 5: Send Authorize Card Command
**Lines 175-179** - Only executes after Step 4 completes:
```python
c = self.celery.send_task(
    "accounting_service.charge",
    args=[env],
    headers={"saga_id": saga_id, "message_type": "command:authorize_card"},
)
```

### Step 6: Receive Card Authorized Reply
**Line 181** - Orchestrator blocks until reply:
```python
charge_result = c.get(timeout=timeout)  # BLOCKS until accounting replies
```

### Step 7: Send Approve Ticket Command
**Lines 193-197** - Only executes after Step 6 completes:
```python
d = self.celery.send_task(
    "restaurant_service.approve_ticket",
    args=[env],
    headers={"saga_id": saga_id, "message_type": "command:approve_ticket"},
)
```

### Step 8: Send Approve Order Command
**Lines 207-211** - Final step:
```python
e = self.celery.send_task(
    "order_service.approve_order",
    args=[env],
    headers={"saga_id": saga_id, "message_type": "command:approve_order"},
)
```

## How Ordering is Enforced

**Key Insight**: The ordering is enforced by **sequential Python execution** combined with **blocking `.get()` calls**.

```
Python Execution Flow:
Line 148-152: send_task(verify_customer)     ← Sends message immediately
Line 153:     a.get()                        ← BLOCKS until reply received
Line 161-165: send_task(create_ticket)       ← Only executes after line 153
Line 167:     b.get()                        ← BLOCKS until reply received
Line 175-179: send_task(authorize_card)      ← Only executes after line 167
...and so on
```

**Without `.get()` blocking**: All commands would be sent immediately and processed in parallel with no guaranteed order.

**With `.get()` blocking**: Each step waits for the previous step to complete before proceeding.

## Project Structure

```
saga_demo/
├── common/                    # Shared schemas and utilities
│   ├── schemas.py            # Pydantic models
│   └── celery_utils.py       # Celery configuration
├── order_service/            # Orchestrator service
│   ├── orchestrator.py       # Main saga logic (8-step flow)
│   ├── main.py              # FastAPI app
│   ├── store.py             # In-memory order store
│   └── tasks.py             # Celery tasks
├── consumer_service/         # Customer verification
├── restaurant_service/       # Kitchen/ticket management
├── accounting_service/       # Payment processing
└── docker-compose.yml       # Full stack setup
```

## Quick Start

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Start RabbitMQ
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3-management

# Start each service (separate terminals)
cd order_service && uvicorn main:app --port 8001
cd consumer_service && uvicorn main:app --port 8002
cd restaurant_service && uvicorn main:app --port 8003
cd accounting_service && uvicorn main:app --port 8004

# Start Celery workers (separate terminals)
cd order_service && celery -A celery_app worker --loglevel=info
cd consumer_service && celery -A celery_app worker --loglevel=info
cd restaurant_service && celery -A celery_app worker --loglevel=info
cd accounting_service && celery -A celery_app worker --loglevel=info
```

### Docker Compose (Recommended)
```bash
# Start everything
docker compose up --build

# Services will be available at:
# Order Service: http://localhost:8001
# Consumer Service: http://localhost:8002
# Restaurant Service: http://localhost:8003
# Accounting Service: http://localhost:8004
# RabbitMQ Management: http://localhost:15672 (guest/guest)
```

## Testing the Saga

### Happy Path
```bash
# Create an order (triggers the 8-step saga)
curl -X POST http://localhost:8001/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer-123",
    "restaurant_id": "restaurant-456", 
    "items": [{"name": "burger", "price": 12.99}],
    "total": 12.99
  }'

# Check saga status
curl http://localhost:8001/sagas/{saga_id}

# List all sagas
curl http://localhost:8001/sagas
```

### Failure Path (Test Compensations)
```bash
# Trigger a failure in the accounting service
curl -X POST http://localhost:8001/orders \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer-123",
    "restaurant_id": "restaurant-456", 
    "items": [{"name": "burger", "price": 12.99}],
    "total": 12.99,
    "simulate_failure": "accounting"
  }'
```

## Learning Notes

### What This Demo Shows
- ✅ **Saga Orchestration**: Central orchestrator coordinates distributed transactions
- ✅ **Message Envelopes**: Correlation IDs for tracing across services
- ✅ **Compensation Logic**: Automatic rollback when steps fail
- ✅ **Service Isolation**: Each service runs independently with its own tasks
- ✅ **Sequential Ordering**: Simple blocking approach for learning

### What This Demo Doesn't Include (Production Concerns)
- ❌ **Durable Saga State**: Uses in-memory storage (ephemeral)
- ❌ **Async Orchestration**: Uses blocking `.get()` calls
- ❌ **Retry Logic**: No automatic retries for failed operations
- ❌ **Dead Letter Queues**: No handling of permanently failed messages
- ❌ **Observability**: Basic logging only, no metrics/tracing
- ❌ **Security**: No authentication or authorization

## Next Steps

1. **Add Integration Tests**: Automated end-to-end saga testing
2. **Persistent State**: Replace in-memory stores with Redis/PostgreSQL
3. **Async Orchestration**: Event-driven saga implementation
4. **Observability**: Add metrics, distributed tracing, and dashboards
5. **Error Handling**: Retry policies, circuit breakers, dead letter queues

## References

Based on the Create-Order Saga pattern from microservices architecture literature, demonstrating how to implement choreography-based distributed transactions in a learning environment.



# messaging:

## 1. Create the message content (envelope)
env = _make_envelope("command:verify_customer", saga_id, order)

## 2. Send message to broker, get back a "tracking receipt"
a = self.celery.send_task(
    "consumer_service.verify_customer",  # Which task to run
    args=[env],                          # The message content (envelope)
    headers={"saga_id": saga_id, ...}    # Extra metadata
)

## 3. Use the "tracking receipt" to wait for and get the result
customer_result = a.get(timeout=timeout)