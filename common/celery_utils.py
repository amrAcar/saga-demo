from celery import Celery
import os


def make_celery(app_name: str) -> Celery:
    """Create and return a configured Celery instance.

    For the demo, we use a simpler approach: all services share the same
    broker and can discover each other's tasks by name. Task routing is
    handled by task name prefixes (e.g., 'consumer_service.*').
    """
    broker = os.getenv("BROKER_URL", "amqp://guest:guest@localhost//")
    backend = os.getenv("CELERY_RESULT_BACKEND", "rpc://")

    celery = Celery(app_name, broker=broker, backend=backend)
    celery.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        # Include tasks from other services for discovery
        include=[
            'consumer_service.tasks',
            'restaurant_service.tasks', 
            'accounting_service.tasks',
            'order_service.tasks'
        ]
    )
    return celery
