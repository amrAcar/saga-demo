from .celery_app import celery
import uuid
import time
from typing import Dict, Any


@celery.task(name="accounting_service.authorize_card")
def authorize_card(envelope: Dict[str, Any]):
    """Step 5: Authorize the customer's payment card.

    This creates a temporary authorization hold on the card but doesn't
    actually charge it yet. Returns an authorization_id for later charging.
    """
    time.sleep(0.5)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    if payload.get("simulate_failure") == "accounting":
        return {"success": False, "detail": "Simulated card authorization failure"}

    auth_id = f"auth-{uuid.uuid4().hex[:8]}"
    return {"success": True, "detail": "Card authorized", "data": {"authorization_id": auth_id}}


@celery.task(name="accounting_service.charge")
def charge(envelope: Dict[str, Any]):
    """Step 8: Actually charge the authorized card.

    This converts the authorization into an actual charge. Expects an
    authorization_id from the previous authorize_card step.
    """
    time.sleep(0.5)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    if payload.get("simulate_failure") == "charging":
        return {"success": False, "detail": "Simulated charging failure"}

    payment_id = f"pay-{uuid.uuid4().hex[:8]}"
    auth_id = payload.get("authorization_id", "unknown")
    return {"success": True, "detail": f"Charged against authorization {auth_id}", "data": {"payment_id": payment_id, "authorization_id": auth_id}}


@celery.task(name="accounting_service.rollback_charge")
def rollback_charge(envelope: Dict[str, Any]):
    """Compensation: rollback a payment (only needed if actually charged).

    This would refund the actual charge. Authorization expiry handles
    the authorization hold automatically.
    """
    time.sleep(0.2)
    payload = envelope.get("payload", {}) if isinstance(envelope, dict) else {}
    payment_id = payload.get("payment_id")
    return {"success": True, "detail": f"Rolled back payment {payment_id}", "data": payload}
