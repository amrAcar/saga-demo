"""Saga orchestrator module.

This module implements a small learning-grade Saga orchestrator. The purpose is to
demonstrate how an orchestrator sequences distributed steps across services using
Celery as the message broker / task runner.

Key concepts shown here:
- message envelope: we send a small envelope to tasks that includes `type`,
  `saga_id`, `correlation_id`, `payload`, and optional `metadata`.
- saga_store: a simple in-memory dictionary that holds saga instances (ephemeral).
- orchestration: `start_saga` shows a linear sequence of steps and how to
  trigger compensations when a step fails.

Important: this is a learning/demo implementation. In production you'd want
durable storage for saga state, robust retry/timeout handling, and more
observability.
"""

from typing import Dict, Any, Optional
import uuid
import logging
from datetime import datetime

from . import celery_app as default_celery_app

logger = logging.getLogger(__name__)


def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string.

    We use simple timestamps in the saga record for debugging/inspection.
    """
    return datetime.utcnow().isoformat() + "Z"


def _make_envelope(message_type: str, saga_id: str, payload: dict, metadata: Optional[dict] = None) -> dict:
    """Create a small message envelope that services will expect.

    Fields:
    - type: the logical message type (e.g. "command:verify_customer")
    - saga_id: id of the saga instance (enables correlation)
    - correlation_id: unique id for this message instance (useful for tracing)
    - payload: the business payload (e.g. order data)
    - metadata: optional headers/extra info
    """
    return {
        "type": message_type,
        "saga_id": saga_id,
        "correlation_id": str(uuid.uuid4()),
        "payload": payload,
        "metadata": metadata or {},
    }


class SagaOrchestrator:
    """Orchestrates a Saga using Celery tasks.

    Implementation notes (learning-grade):
    - `saga_store` is an in-memory dict: {saga_id: saga_record}
    - Each `saga_record` has the shape:
      {
        "saga_id": <str>,
        "status": "in_progress" | "succeeded" | "failed",
        "order": <original_payload>,
        "started_at": <timestamp>,
        "updated_at": <timestamp>,
        "steps": [ {"name":..., "result":..., "timestamp":...}, ... ]
      }

    - Steps are appended as they complete. On failure we call compensating
      tasks for previously completed steps in reverse order (fire-and-forget).
    - The orchestrator calls remote tasks by their Celery task name and waits
      synchronously for a result (`AsyncResult.get(timeout=...)`) — this keeps
      the demo simple and easy to follow. In production you'd likely handle
      results asynchronously and persist state durably.
    """

    def __init__(self, celery_app=None):
        # allow injecting a fake Celery for unit tests; otherwise use the
        # default Celery instance configured in `order_service/celery_app.py`.
        self.celery = celery_app or default_celery_app.celery

        # in-memory saga store. Keys are saga_id and values are saga records
        # as documented above. This is intentionally simple for the demo.
        self.saga_store: Dict[str, Dict[str, Any]] = {}

    def _new_saga_record(self, saga_id: str, order: dict) -> Dict[str, Any]:
        """Create a fresh saga record structure and return it."""
        now = _now_iso()
        return {
            "saga_id": saga_id,
            "status": "in_progress",
            "order": order,
            "started_at": now,
            "updated_at": now,
            "steps": [],
        }

    def _append_step(self, saga_id: str, name: str, result: dict) -> None:
        """Append a step result to the saga's steps list and update timestamp.

        Each step is stored as a dict with a name, the result returned by the
        service, and a timestamp for when the step completed.
        """
        saga = self.saga_store.get(saga_id)
        if not saga:
            # defensive: if saga isn't present we create a minimal record
            saga = self._new_saga_record(saga_id, order={})
            self.saga_store[saga_id] = saga

        step = {
            "name": name,
            "result": result,
            "timestamp": _now_iso(),
        }
        saga["steps"].append(step)
        saga["updated_at"] = _now_iso()

    def start_saga(self, order: dict, timeout: int = 10) -> dict:
        """Start a new Saga for the provided order payload.

        This method implements the full 8-step Create-Order Saga:
        1. Send Verify Consumer command → Consumer Service
        2. Receive Consumer Verified reply  
        3. Send Create Ticket command → Kitchen Service
        4. Receive Ticket Created reply
        5. Send Authorize Card command → Accounting Service  
        6. Receive Card Authorized reply
        7. Send Approve Ticket command → Kitchen Service
        8. Send Approve Order command → Order Service

        The saga completes with card authorization (funds reserved). Actual 
        charging typically happens later in a separate settlement process.

        If any step returns a result with `success: False` we treat that as a
        failure, trigger compensating tasks for previously successful steps,
        mark the saga as failed, and return the failure result.

        For the learning demo we wait synchronously for task results using
        Celery's AsyncResult.get(timeout=...). That keeps the example simple.
        """
        saga_id = str(uuid.uuid4())
        # create and store the saga record
        record = self._new_saga_record(saga_id, order)
        self.saga_store[saga_id] = record

        try:
            # ----------------------
            # Step 1: verify customer
            # ----------------------
            # Build an explicit envelope so services receive consistent input
            env = _make_envelope("command:verify_customer", saga_id, order)
            # send_task calls a named Celery task registered by a different
            # service. We pass a small headers dict for convenience.
            a = self.celery.send_task(
                "consumer_service.verify_customer",    # the function to be called
                args=[env],
                headers={"saga_id": saga_id, "message_type": "command:verify_customer"},
            )
            customer_result = a.get(timeout=timeout)
            # store the step outcome in the saga record
            self._append_step(saga_id, "consumer.verify", customer_result)
            if not customer_result.get("success"):
                # raise to jump to compensation logic below
                raise Exception("customer verification failed: %s" % (customer_result.get("detail"),))

            # -----------------------------------------------
            # Step 2: create restaurant ticket/reservation
            # -----------------------------------------------
            env = _make_envelope("command:create_reservation", saga_id, order)
            b = self.celery.send_task(
                "restaurant_service.create_ticket",
                args=[env],
                headers={"saga_id": saga_id, "message_type": "command:create_reservation"},
            )
            ticket_result = b.get(timeout=timeout)
            self._append_step(saga_id, "restaurant.create", ticket_result)
            if not ticket_result.get("success"):
                raise Exception("restaurant booking failed: %s" % (ticket_result.get("detail"),))

            # ----------------------
            # Step 5: authorize card (accounting)
            # ----------------------
            env = _make_envelope("command:authorize_card", saga_id, order)
            c = self.celery.send_task(
                "accounting_service.authorize_card",
                args=[env],
                headers={"saga_id": saga_id, "message_type": "command:authorize_card"},
            )
            auth_result = c.get(timeout=timeout)
            self._append_step(saga_id, "accounting.authorize", auth_result)
            if not auth_result.get("success"):
                raise Exception("card authorization failed: %s" % (auth_result.get("detail"),))

            # ----------------------
            # Step 4: approve ticket (kitchen / restaurant)
            # ----------------------
            # send a command to approve the ticket we previously created
            approve_payload = {"order_id": order.get("order_id"), "reservation_id": self.saga_store[saga_id]["steps"][1]["result"].get("data", {}).get("reservation_id")}
            env = _make_envelope("command:approve_ticket", saga_id, approve_payload)
            d = self.celery.send_task(
                "restaurant_service.approve_ticket",
                args=[env],
                headers={"saga_id": saga_id, "message_type": "command:approve_ticket"},
            )
            approve_ticket_result = d.get(timeout=timeout)
            self._append_step(saga_id, "restaurant.approve", approve_ticket_result)
            if not approve_ticket_result.get("success"):
                raise Exception("approve ticket failed: %s" % (approve_ticket_result.get("detail"),))

            # ----------------------
            # Step 8: approve order (send command to Order Service itself)
            # ----------------------
            approve_order_payload = {"order_id": order.get("order_id")}
            env = _make_envelope("command:approve_order", saga_id, approve_order_payload)
            e = self.celery.send_task(
                "order_service.approve_order",
                args=[env],
                headers={"saga_id": saga_id, "message_type": "command:approve_order"},
            )
            approve_order_result = e.get(timeout=timeout)
            self._append_step(saga_id, "order.approve", approve_order_result)
            if not approve_order_result.get("success"):
                raise Exception("approve order failed: %s" % (approve_order_result.get("detail"),))

            # mark saga as succeeded
            self.saga_store[saga_id]["status"] = "succeeded"
            self.saga_store[saga_id]["updated_at"] = _now_iso()
            logger.info("Saga %s completed", saga_id)
            return {"saga_id": saga_id, "success": True, "details": "Saga completed"}

        except Exception as exc:
            # on any exception we capture the reason, trigger compensations,
            # and return a failure payload. Saga record status is updated to
            # 'failed' so clients can see the final outcome.
            reason = str(exc)
            logger.warning("Saga %s failed: %s", saga_id, reason)
            self.saga_store[saga_id]["status"] = "failed"
            self.saga_store[saga_id]["updated_at"] = _now_iso()
            # Trigger compensations for successful steps (reverse order)
            self._compensate(saga_id, reason)
            return {"saga_id": saga_id, "success": False, "reason": reason}

    def _compensate(self, saga_id: str, reason: str) -> None:
        """Run compensating actions for steps that completed earlier.

        For simplicity compensations are sent as fire-and-forget Celery tasks.
        In production you'd likely implement retry logic and persistence for
        compensation attempts so that failed compensations are retried or
        escalated.
        """
        steps = self.saga_store.get(saga_id, {}).get("steps", [])
        # iterate in reverse order: undo the latest successful step first
        for step in reversed(steps):
            name = step.get("name")
            result = step.get("result")
            try:
                if name == "restaurant.create" and result.get("success"):
                    # cancel reservation on the restaurant service
                    payload = {
                        "reservation_id": result.get("data", {}).get("reservation_id"),
                        "saga_id": saga_id,
                        "reason": reason,
                    }
                    env = _make_envelope("command:cancel_reservation", saga_id, payload)
                    self.celery.send_task(
                        "restaurant_service.cancel_reservation",
                        args=[env],
                        headers={"saga_id": saga_id, "message_type": "command:cancel_reservation"},
                    )
                if name == "restaurant.approve" and result.get("success"):
                    # reject the ticket (cancel the approval)
                    payload = {
                        "reservation_id": result.get("data", {}).get("reservation_id", "unknown"),
                        "saga_id": saga_id,
                        "reason": reason,
                    }
                    env = _make_envelope("command:reject_ticket", saga_id, payload)
                    self.celery.send_task(
                        "restaurant_service.reject_ticket",
                        args=[env],
                        headers={"saga_id": saga_id, "message_type": "command:reject_ticket"},
                    )
                if name == "order.approve" and result.get("success"):
                    # reject the order (undo the approval)
                    payload = {
                        "order_id": result.get("data", {}).get("order_id", "unknown"),
                        "saga_id": saga_id,
                        "reason": reason,
                    }
                    env = _make_envelope("command:reject_order", saga_id, payload)
                    self.celery.send_task(
                        "order_service.reject_order",
                        args=[env],
                        headers={"saga_id": saga_id, "message_type": "command:reject_order"},
                    )

            except Exception:
                # If a compensation send fails we log it. In a real system we'd
                # record the failure and schedule retries / alerts.
                logger.exception("Failed to send compensation %s for saga %s", name, saga_id)

    # inspection helpers
    def get_saga(self, saga_id: str) -> Optional[Dict[str, Any]]:
        """Return the raw saga record for inspection (or None if missing).

        The returned record is suitable for returning directly from the
        `/sagas/{saga_id}` endpoint. For presentation/UI you may want to
        convert it to a different shape.
        """
        return self.saga_store.get(saga_id)

    def list_sagas(self) -> Dict[str, Dict[str, Any]]:
        """Return the entire in-memory saga store (useful for debugging)."""
        return self.saga_store
