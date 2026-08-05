"""
Main entry point for QR Transfer application.

Initializes the application, sets up logging, and displays the main window.
"""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.config import get_config
from app.logger import setup_logger, get_logger
from app.ui import MainWindow


def main() -> int:
    """
    Main application entry point.
    
    Returns:
        int: Application exit code
    """
    # Get configuration
    config = get_config()
    
    # Setup logging
    setup_logger(config.logs_folder, config.log_level)
    logger = get_logger()
    
    logger.info(f"=== Starting {config.app_name} v{config.app_version} ===")
    logger.info(f"Python interpreter: {sys.executable}")
    logger.info(f"Application folder: {Path(__file__).parent}")
    
    try:
        # Create Qt application
        app = QApplication(sys.argv)
        
        logger.info("Qt Application created")
        
        # Create and show main window
        window = MainWindow(config)
        window.show()
        
        logger.info("Main window displayed")
        
        # Run application
        return app.exec()
        
    except Exception as e:
        logger.exception(f"Critical error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
