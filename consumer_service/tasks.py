from .celery_app import celery
import time
from typing import Dict, Any


@celery.task(name="consumer_service.verify_customer")
def verify_customer(envelope: Dict[str, Any]):
    """Simulate verifying customer details.

    The orchestrator sends a small envelope:
      {"type":..., "saga_id":..., "correlation_id":..., "payload": {...}}

    This task extracts `payload` from the envelope and uses it as the
    business input. It returns a result dict with a standard shape:
      {"success": bool, "detail": str, "data": {...}}
    """
    # emulate processing
    time.sleep(0.5)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}

    # support the learning demo's simulate_failure flag
    if payload.get("simulate_failure") == "consumer":
        return {"success": False, "detail": "Simulated consumer verification failure"}

    customer_id = payload.get("customer", {}).get("customer_id")
    return {"success": True, "detail": "Customer verified", "data": {"customer_id": customer_id}}


@celery.task(name="consumer_service.revert_verification")
def revert_verification(envelope: Dict[str, Any]):
    """Compensating task for consumer verification (learning-grade stub).

    Accepts an envelope and returns a standard result dict. In a real
    implementation this would undo changes made by `verify_customer`.
    """
    time.sleep(0.2)
    # payload may include saga_id and reason
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    return {"success": True, "detail": "Reverted customer verification", "data": payload}
