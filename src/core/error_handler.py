"""
Comprehensive Error Management System for VeriTrade

Provides standardized error handling, recovery actions, and error statistics.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, List, Any
from datetime import datetime
import logging


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryActionType(Enum):
    """Types of recovery actions."""
    RETRY = "retry"
    RETRY_WITH_BACKOFF = "retry_with_backoff"
    SKIP = "skip"
    ABORT = "abort"
    RESET_CONNECTION = "reset_connection"
    ROLLBACK = "rollback"
    NOTIFY = "notify"


@dataclass
class RecoveryAction:
    """Represents a recovery action to take after an error."""
    action_type: RecoveryActionType
    message: str
    retry_count: int = 0
    delay_seconds: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ErrorStats:
    """Statistics about errors encountered."""
    total_errors: int = 0
    errors_by_type: Dict[str, int] = field(default_factory=dict)
    errors_by_severity: Dict[str, int] = field(default_factory=dict)
    last_error_time: Optional[datetime] = None
    consecutive_errors: int = 0
    max_consecutive_errors: int = 0
    
    def record_error(self, error_type: str, severity: ErrorSeverity):
        """Record an error occurrence."""
        self.total_errors += 1
        self.errors_by_type[error_type] = self.errors_by_type.get(error_type, 0) + 1
        self.errors_by_severity[severity.value] = self.errors_by_severity.get(severity.value, 0) + 1
        self.last_error_time = datetime.now()
        self.consecutive_errors += 1
        self.max_consecutive_errors = max(self.max_consecutive_errors, self.consecutive_errors)
    
    def reset_consecutive(self):
        """Reset consecutive error counter."""
        self.consecutive_errors = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_errors": self.total_errors,
            "errors_by_type": self.errors_by_type,
            "errors_by_severity": self.errors_by_severity,
            "last_error_time": self.last_error_time.isoformat() if self.last_error_time else None,
            "consecutive_errors": self.consecutive_errors,
            "max_consecutive_errors": self.max_consecutive_errors,
        }


class VeriTradeError(Exception):
    """Base exception for all VeriTrade errors."""
    
    def __init__(
        self,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        original_error: Optional[Exception] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.severity = severity
        self.original_error = original_error
        self.context = context or {}
        self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging."""
        return {
            "type": self.__class__.__name__,
            "message": self.message,
            "severity": self.severity.value,
            "timestamp": self.timestamp.isoformat(),
            "context": self.context,
        }


class MT5ConnectionError(VeriTradeError):
    """Error connecting to MetaTrader 5."""
    
    def __init__(self, message: str, original_error: Optional[Exception] = None):
        super().__init__(
            message=message,
            severity=ErrorSeverity.HIGH,
            original_error=original_error,
            context={"component": "mt5_connection"}
        )


class MT5OrderError(VeriTradeError):
    """Error placing or managing orders."""
    
    def __init__(
        self,
        message: str,
        order_details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        super().__init__(
            message=message,
            severity=ErrorSeverity.HIGH,
            original_error=original_error,
            context={"component": "mt5_order", "order_details": order_details or {}}
        )


class VerificationError(VeriTradeError):
    """Error during verification process."""
    
    def __init__(
        self,
        message: str,
        test_type: Optional[str] = None,
        original_error: Optional[Exception] = None
    ):
        super().__init__(
            message=message,
            severity=ErrorSeverity.MEDIUM,
            original_error=original_error,
            context={"component": "verification", "test_type": test_type}
        )


class ConfigurationError(VeriTradeError):
    """Error in configuration."""
    
    def __init__(self, message: str, config_key: Optional[str] = None):
        super().__init__(
            message=message,
            severity=ErrorSeverity.CRITICAL,
            context={"component": "configuration", "config_key": config_key}
        )


class ErrorHandler:
    """
    Comprehensive error handler with recovery strategies.
    
    Features:
    - Standardized error formatting
    - Automatic recovery actions
    - Error statistics tracking
    - Context-aware error handling
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger(__name__)
        self.stats = ErrorStats()
        self.error_handlers: Dict[type, callable] = {}
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default error handlers."""
        self.register_handler(MT5ConnectionError, self._handle_mt5_connection_error)
        self.register_handler(MT5OrderError, self._handle_mt5_order_error)
        self.register_handler(VerificationError, self._handle_verification_error)
        self.register_handler(ConfigurationError, self._handle_configuration_error)
    
    def register_handler(self, error_type: type, handler: callable):
        """Register a custom error handler for a specific error type."""
        self.error_handlers[error_type] = handler
    
    def handle_error(self, error: Exception) -> RecoveryAction:
        """
        Handle an error and return a recovery action.
        
        Args:
            error: The exception to handle
            
        Returns:
            RecoveryAction indicating what to do next
        """
        # Record error in stats
        error_type = type(error).__name__
        severity = getattr(error, 'severity', ErrorSeverity.MEDIUM)
        self.stats.record_error(error_type, severity)
        
        # Log the error
        self._log_error(error)
        
        # Find and execute appropriate handler
        handler = self.error_handlers.get(type(error), self._handle_generic_error)
        try:
            recovery_action = handler(error)
        except Exception as e:
            self.logger.error(f"Error handler failed: {e}")
            recovery_action = RecoveryAction(
                action_type=RecoveryActionType.ABORT,
                message=f"Failed to handle error: {error}"
            )
        
        return recovery_action
    
    def _log_error(self, error: Exception):
        """Log error with appropriate level."""
        severity = getattr(error, 'severity', ErrorSeverity.MEDIUM)
        log_message = f"{type(error).__name__}: {str(error)}"
        
        if severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message, extra={"error_dict": error.to_dict() if hasattr(error, 'to_dict') else {}})
        elif severity == ErrorSeverity.HIGH:
            self.logger.error(log_message, extra={"error_dict": error.to_dict() if hasattr(error, 'to_dict') else {}})
        elif severity == ErrorSeverity.MEDIUM:
            self.logger.warning(log_message, extra={"error_dict": error.to_dict() if hasattr(error, 'to_dict') else {}})
        else:
            self.logger.info(log_message, extra={"error_dict": error.to_dict() if hasattr(error, 'to_dict') else {}})
    
    def _handle_mt5_connection_error(self, error: MT5ConnectionError) -> RecoveryAction:
        """Handle MT5 connection errors."""
        return RecoveryAction(
            action_type=RecoveryActionType.RESET_CONNECTION,
            message="Attempting to reset MT5 connection",
            retry_count=3,
            delay_seconds=5.0,
            metadata={"error": str(error)}
        )
    
    def _handle_mt5_order_error(self, error: MT5OrderError) -> RecoveryAction:
        """Handle MT5 order errors."""
        return RecoveryAction(
            action_type=RecoveryActionType.RETRY_WITH_BACKOFF,
            message="Retrying order operation with backoff",
            retry_count=3,
            delay_seconds=1.0,
            metadata={"error": str(error), "order_details": error.context.get("order_details")}
        )
    
    def _handle_verification_error(self, error: VerificationError) -> RecoveryAction:
        """Handle verification errors."""
        test_type = error.context.get("test_type")
        if test_type in ["adversarial", "recovery"]:
            # These tests are expected to potentially fail
            return RecoveryAction(
                action_type=RecoveryActionType.SKIP,
                message=f"Skipping {test_type} test after failure",
                metadata={"error": str(error)}
            )
        else:
            return RecoveryAction(
                action_type=RecoveryActionType.ABORT,
                message="Aborting verification due to critical error",
                metadata={"error": str(error)}
            )
    
    def _handle_configuration_error(self, error: ConfigurationError) -> RecoveryAction:
        """Handle configuration errors."""
        return RecoveryAction(
            action_type=RecoveryActionType.ABORT,
            message=f"Cannot proceed: {error}",
            metadata={"config_key": error.context.get("config_key")}
        )
    
    def _handle_generic_error(self, error: Exception) -> RecoveryAction:
        """Handle generic errors not covered by specific handlers."""
        severity = getattr(error, 'severity', ErrorSeverity.MEDIUM)
        
        if severity >= ErrorSeverity.HIGH:
            return RecoveryAction(
                action_type=RecoveryActionType.ABORT,
                message=f"Critical error occurred: {error}"
            )
        else:
            return RecoveryAction(
                action_type=RecoveryActionType.RETRY,
                message="Retrying operation",
                retry_count=1
            )
    
    def get_stats(self) -> ErrorStats:
        """Get current error statistics."""
        return self.stats
    
    def reset_stats(self):
        """Reset error statistics."""
        self.stats = ErrorStats()
