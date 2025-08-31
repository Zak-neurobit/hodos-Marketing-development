"""
Logging module for HODOS Marketing Platform
Exports the logger from monitoring module for compatibility
"""

from core.monitoring import logger

# Export logger for backward compatibility
__all__ = ["logger"]