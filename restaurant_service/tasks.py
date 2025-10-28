from .celery_app import celery
import uuid
import time
from typing import Dict, Any


@celery.task(name="restaurant_service.create_ticket")
def create_ticket(envelope: Dict[str, Any]):
    """Simulate creating a restaurant reservation.

    The orchestrator sends an envelope; this task extracts `payload` and
    performs the reservation logic. The result includes a reservation id in
    `data` on success. Supports `simulate_failure` for demo testing.
    """
    time.sleep(0.5)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    if payload.get("simulate_failure") == "restaurant":
        return {"success": False, "detail": "Simulated restaurant booking failure"}

    reservation_id = f"resv-{uuid.uuid4().hex[:8]}"
    return {"success": True, "detail": "Reservation created", "data": {"reservation_id": reservation_id}}


@celery.task(name="restaurant_service.cancel_reservation")
def cancel_reservation(envelope: Dict[str, Any]):
    """Compensation: cancel a reservation (stubbed).

    Expects an envelope with payload that includes `reservation_id` and
    `saga_id`. Returns a standard result dict.
    """
    time.sleep(0.2)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    reservation_id = payload.get("reservation_id")
    return {"success": True, "detail": f"Cancelled reservation {reservation_id}", "data": payload}


@celery.task(name="restaurant_service.approve_ticket")
def approve_ticket(envelope: Dict[str, Any]):
    """Approve a previously created ticket/reservation.

    For the demo this simply acknowledges the approval. Real systems would
    change reservation state and possibly notify other components.
    """
    time.sleep(0.1)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    reservation_id = payload.get("reservation_id")
    order_id = payload.get("order_id")
    return {"success": True, "detail": f"Approved reservation {reservation_id}", "data": {"reservation_id": reservation_id, "order_id": order_id}}


@celery.task(name="restaurant_service.reject_ticket")
def reject_ticket(envelope: Dict[str, Any]):
    """Compensation: reject a ticket (cancel the approval).

    This reverses the approve_ticket operation.
    """
    time.sleep(0.2)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    reservation_id = payload.get("reservation_id")
    return {"success": True, "detail": f"Unapproved reservation {reservation_id}", "data": payload}
