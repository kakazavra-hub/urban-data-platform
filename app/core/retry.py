import logging
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")
logger = logging.getLogger(__name__)


def retry_call(
    operation: Callable[[], T],
    attempts: int = 3,
    initial_delay: float = 2.0,
    retry_on: Callable[[Exception], bool] | None = None,
) -> T:
    """Выполняет операцию повторно с экспоненциальной задержкой."""
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except Exception as exc:
            if attempt == attempts or (retry_on is not None and not retry_on(exc)):
                raise
            delay = initial_delay * (2 ** (attempt - 1))
            logger.warning("Попытка %s/%s завершилась ошибкой; повтор через %s сек.",
                           attempt, attempts, delay, exc_info=True)
            time.sleep(delay)
    raise RuntimeError("Недостижимая ветка повторных попыток")
