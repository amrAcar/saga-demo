# restaurant_service package
# Ensure tasks are imported so Celery registers them when the package is loaded
from . import tasks  # noqa: F401
