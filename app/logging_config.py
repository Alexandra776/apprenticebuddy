"""Central logging setup: rotating file log plus console output."""
import logging
import os
import sys
from logging.handlers import RotatingFileHandler

LOG_FORMAT = "%(asctime)s %(levelname)s [%(module)s] %(message)s"


def configure_logging(app):
    """Attach handlers to the Flask app logger.

    Existing handlers are removed first so repeated app creation (for example
    in tests) never produces duplicate log lines.
    """
    logger = app.logger
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(LOG_FORMAT)

    if app.testing:
        logger.addHandler(logging.NullHandler())
        return

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    logger.addHandler(console)

    if app.config["LOG_TO_FILE"]:
        try:
            os.makedirs(app.config["LOG_DIR"], exist_ok=True)
            file_handler = RotatingFileHandler(
                os.path.join(app.config["LOG_DIR"], "apprenticebuddy.log"),
                maxBytes=1_000_000,
                backupCount=3,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except OSError as exc:  # read-only file systems on some hosts
            logger.warning("File logging disabled: %s", exc)
