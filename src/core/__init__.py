"""
VeriTrade Core Package

Core utilities for error handling, logging, configuration, and retry mechanisms.
"""

from .error_handler import (
    ErrorHandler,
    RecoveryAction,
    ErrorStats,
    VeriTradeError,
    MT5ConnectionError,
    MT5OrderError,
    VerificationError,
    ConfigurationError,
)
from .retry import RetryConfig, retry_with_backoff
from .logger import get_logger, setup_logging
from .config import Config, load_config

__all__ = [
    # Error Handler
    "ErrorHandler",
    "RecoveryAction",
    "ErrorStats",
    "VeriTradeError",
    "MT5ConnectionError",
    "MT5OrderError",
    "VerificationError",
    "ConfigurationError",
    # Retry
    "RetryConfig",
    "retry_with_backoff",
    # Logger
    "get_logger",
    "setup_logging",
    # Config
    "Config",
    "load_config",
]
