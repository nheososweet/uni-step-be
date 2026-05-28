import logging
import sys

import structlog

from app.core.config import settings


def configure_logging() -> None:
    """Cấu hình structlog.

    - Development: output dễ đọc với màu sắc (ConsoleRenderer)
    - Production: JSON output để ship sang log aggregator (Loki, CloudWatch, etc.)
    """
    shared_processors: list = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    if settings.is_production:
        renderer = structlog.processors.JSONRenderer()
    else:
        renderer = structlog.dev.ConsoleRenderer()

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(logging.DEBUG if settings.DEBUG else logging.INFO)

    # Tắt propagate trên uvicorn để tránh double-log
    # (uvicorn tự có handler riêng, nếu để propagate=True thì log in 2 lần)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers = []
        lg.propagate = True

    # Chỉ log SQL khi DEBUG=true, và chỉ ở WARNING trở lên khi production
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.DEBUG else logging.WARNING
    )

    # Tắt hoàn toàn các logger thư viện thường xuyên spam ở DEBUG
    for noisy in (
        "python_multipart",     # log từng byte của form-data upload
        "multipart",
        "httpcore",
        "httpx",
        "asyncio",
        "watchfiles",           # hot-reload watcher
    ):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def get_logger(name: str = __name__) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
