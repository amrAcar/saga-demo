from .celery_app import celery
from .store import approve_order
from typing import Dict, Any
import time


@celery.task(name="order_service.approve_order")
def approve_order_task(envelope: Dict[str, Any]):
    """Task to approve an order record.

    The orchestrator will send this command as the final step in the saga.
    """
    time.sleep(0.1)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    order_id = payload.get("order_id")
    approve_order(order_id)
    return {"success": True, "detail": f"Order {order_id} approved", "data": {"order_id": order_id}}


@celery.task(name="order_service.reject_order")
def reject_order_task(envelope: Dict[str, Any]):
    """Compensation: reject an order (undo approval).

    This reverses the approve_order operation.
    """
    time.sleep(0.1)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    order_id = payload.get("order_id")
    
    # In a real system, this would update order status to 'rejected'
    # For the demo, we just log it
    return {"success": True, "detail": f"Order {order_id} rejected", "data": payload}
