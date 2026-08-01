"""
Logging system for QR Transfer application.

Uses loguru for structured, production-quality logging.
Logs are written to both file and console.
"""

import sys
from pathlib import Path

from loguru import logger


def setup_logger(log_folder: Path, log_level: str = "INFO") -> None:
    """
    Configure the logging system.
    
    Args:
        log_folder: Directory where log files will be stored
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Remove default handler
    logger.remove()
    
    # Create logs directory if it doesn't exist
    log_folder.mkdir(parents=True, exist_ok=True)
    
    # Add console handler with color formatting
    logger.add(
        sys.stderr,
        format="<level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True,
    )
    
    # Add file handler
    log_file = log_folder / "qr_transfer.log"
    logger.add(
        str(log_file),
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=log_level,
        rotation="00:00",  # Rotate at midnight
        retention="30 days",  # Keep 30 days of logs
    )
    
    logger.info(f"Logging initialized - Level: {log_level}, Folder: {log_folder}")


def get_logger():
    """
    Get the configured logger instance.
    
    Returns:
        Logger: Configured loguru logger
    """
    return logger
