"""
VeriTrade - AI-Powered Trading System Verification Framework
"""

__version__ = "0.1.0"
__author__ = "VeriTrade Team"

from .core import (
    ErrorHandler,
    RecoveryAction,
    ErrorStats,
    RetryConfig,
    Config,
    get_logger,
    load_config,
)

__all__ = [
    "__version__",
    # Core components
    "ErrorHandler",
    "RecoveryAction",
    "ErrorStats",
    "RetryConfig",
    "Config",
    "get_logger",
    "load_config",
]
