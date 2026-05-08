"""Structured logging setup."""

import logging
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Any, Dict

from pythonjsonlogger import jsonlogger


request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get()
        return True


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    fmt = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s",
        rename_fields={"asctime": "ts", "levelname": "level"},
    )
    handler.setFormatter(fmt)
    handler.addFilter(RequestIdFilter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    # Quiet noisy libs
    for name in ("uvicorn.access", "sqlalchemy.engine", "passlib"):
        logging.getLogger(name).setLevel("WARNING")


def gen_request_id() -> str:
    return uuid.uuid4().hex[:12]


def log_event(name: str, **fields: Any) -> None:
    """Emit a structured event log."""
    payload: Dict[str, Any] = {"event": name, **fields}
    logging.getLogger("app.event").info(payload)


class Timer:
    def __enter__(self) -> "Timer":
        self.start = time.perf_counter()
        return self

    def __exit__(self, *exc) -> None:
        self.elapsed_ms = int((time.perf_counter() - self.start) * 1000)
