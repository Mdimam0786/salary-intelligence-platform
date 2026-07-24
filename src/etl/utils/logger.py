"""
logger.py
Shared logging utility for the Salary Intelligence Platform.

Why it exists (interview talking point):
Enterprise ETL pipelines must be observable. A pipeline that fails silently in
production is a liability. This module gives every ETL script a consistent,
timestamped, file + console logger so failures, row counts, and data quality
issues are always traceable after the fact.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

LOG_DIR = Path(__file__).resolve().parents[3] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger that writes to both a per-run log file
    and stdout. Safe to call multiple times (won't duplicate handlers).
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    run_stamp = datetime.now().strftime("%Y%m%d")
    file_handler = logging.FileHandler(LOG_DIR / f"pipeline_{run_stamp}.log")
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
