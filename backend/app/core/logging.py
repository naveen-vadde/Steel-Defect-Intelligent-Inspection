"""Structured key=value logging. Never log passwords, tokens or image contents."""
import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(logging.Formatter("%(asctime)s level=%(levelname)s logger=%(name)s %(message)s"))
    root.addHandler(h)
    root.setLevel(level)


def log_event(logger: logging.Logger, event: str, **fields) -> None:
    blocked = {"password", "token", "secret", "authorization"}
    safe = {k: v for k, v in fields.items() if k.lower() not in blocked}
    logger.info("event=%s %s", event, " ".join(f"{k}={v}" for k, v in safe.items()))
