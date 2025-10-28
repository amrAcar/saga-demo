# consumer_service package
# Import tasks so Celery discovers/registers them when the package is imported
from . import tasks  # noqa: F401
