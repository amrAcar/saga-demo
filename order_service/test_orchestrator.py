"""Unit-style tests for the SagaOrchestrator using a fake Celery send_task implementation.

These are not full integration tests (they don't require RabbitMQ/Celery running).
They exercise the orchestrator control flow by providing a fake Celery that returns
preconfigured AsyncResult-like objects.
"""

from order_service.orchestrator import SagaOrchestrator


class FakeAsyncResult:
    def __init__(self, value):
        self._value = value

    def get(self, timeout=None):
        return self._value


class FakeCelery:
    def __init__(self, responses):
        """responses: dict mapping task_name -> return value for get()"""
        self.responses = responses
        self.sent = []

    def send_task(self, name, args=None, headers=None):
        # record sends (useful for checking compensations were triggered)
        self.sent.append({"name": name, "args": args, "headers": headers})
        if name in self.responses:
            return FakeAsyncResult(self.responses[name])
        return FakeAsyncResult({"success": True, "detail": "default"})


def test_happy_path():
    responses = {
        "consumer_service.verify_customer": {"success": True, "detail": "ok", "data": {"customer_id": "c1"}},
        "restaurant_service.create_ticket": {"success": True, "detail": "reserved", "data": {"reservation_id": "r1"}},
        "accounting_service.charge": {"success": True, "detail": "charged", "data": {"payment_id": "p1"}},
    }
    fake = FakeCelery(responses)
    orch = SagaOrchestrator(celery_app=fake)
    order = {"order_id": "o1", "customer": {"customer_id": "c1"}, "restaurant_id": "rest1", "amount": 12.3}
    result = orch.start_saga(order)
    assert result["success"] is True


def test_failure_triggers_compensation():
    responses = {
        "consumer_service.verify_customer": {"success": True, "detail": "ok", "data": {"customer_id": "c1"}},
        "restaurant_service.create_ticket": {"success": True, "detail": "reserved", "data": {"reservation_id": "r1"}},
        # force accounting failure
        "accounting_service.charge": {"success": False, "detail": "insufficient funds"},
    }
    fake = FakeCelery(responses)
    orch = SagaOrchestrator(celery_app=fake)
    order = {"order_id": "o2", "customer": {"customer_id": "c1"}, "restaurant_id": "rest1", "amount": 1000.0}
    result = orch.start_saga(order)
    assert result["success"] is False
    # compensation should have sent cancel_reservation and revert_verification
    sent_names = [s["name"] for s in fake.sent]
    assert "restaurant_service.cancel_reservation" in sent_names
    assert "consumer_service.revert_verification" in sent_names


if __name__ == "__main__":
    test_happy_path()
    test_failure_triggers_compensation()
    print("Tests ran (fake) — happy path and failure compensation checks passed.")
