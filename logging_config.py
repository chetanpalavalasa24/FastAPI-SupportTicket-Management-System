import logging
import os
from logging.handlers import RotatingFileHandler


LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "application.log")

os.makedirs(LOG_DIR, exist_ok=True)


logger = logging.getLogger("support_ticket_system")

logger.setLevel(logging.INFO)
logger.propagate = False


formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s - %(message)s"
)


if not logger.handlers:

    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )

    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()

    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)