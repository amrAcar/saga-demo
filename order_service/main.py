from fastapi import FastAPI, HTTPException
from .orchestrator import SagaOrchestrator
from .schemas import OrderRequest
from .store import create_order, get_order

app = FastAPI(title="order_service")

orchestrator = SagaOrchestrator()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/orders")
async def create_order_endpoint(order: OrderRequest):
    """Entry point to create an order and start its Create-Order Saga.

    For the demo we create a simple in-memory order record first, then start
    the orchestrator which will send commands to other services and finally
    approve the order (via a Celery command) when the saga completes.
    """
    # create the order record (in-memory)
    create_order(order.dict())

    # start the saga orchestration
    result = orchestrator.start_saga(order.dict())
    if result.get("success"):
        # return the updated order as confirmation
        o = get_order(order.order_id)
        return {"status": "ok", "result": result, "order": o}
    else:
        raise HTTPException(status_code=500, detail=result)


@app.get("/sagas/{saga_id}")
async def get_saga(saga_id: str):
    saga = orchestrator.get_saga(saga_id)
    if saga is None:
        raise HTTPException(status_code=404, detail={"error": "not_found"})
    return saga


@app.get("/sagas")
async def list_sagas():
    return orchestrator.list_sagas()
