import logging


def vytvor_logger(cesta):
    logger = logging.Logger(str(cesta), level=logging.INFO)

    zapisovac = logging.FileHandler(cesta, encoding="utf-8")
    zapisovac.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)s | "
        "PID=%(process)d | vlakno=%(threadName)s | %(message)s"
    ))

    logger.addHandler(zapisovac)
    return logger


def zavri_logger(logger):
    for zapisovac in list(logger.handlers):
        zapisovac.close()
        logger.removeHandler(zapisovac)