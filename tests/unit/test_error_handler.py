"""
Unit tests for VeriTrade core components.
"""

import pytest
from src.core.error_handler import (
    ErrorHandler,
    ErrorStats,
    ErrorSeverity,
    RecoveryActionType,
    VeriTradeError,
    MT5ConnectionError,
    ConfigurationError,
)


class TestErrorSeverity:
    """Test ErrorSeverity enum."""
    
    def test_severity_values(self):
        """Test that severity levels have correct values."""
        assert ErrorSeverity.LOW.value == "low"
        assert ErrorSeverity.MEDIUM.value == "medium"
        assert ErrorSeverity.HIGH.value == "high"
        assert ErrorSeverity.CRITICAL.value == "critical"


class TestErrorStats:
    """Test ErrorStats dataclass."""
    
    def test_initial_state(self):
        """Test initial state of ErrorStats."""
        stats = ErrorStats()
        assert stats.total_errors == 0
        assert stats.consecutive_errors == 0
        assert stats.max_consecutive_errors == 0
        assert stats.last_error_time is None
    
    def test_record_error(self):
        """Test recording errors."""
        stats = ErrorStats()
        stats.record_error("TestError", ErrorSeverity.MEDIUM)
        
        assert stats.total_errors == 1
        assert stats.errors_by_type["TestError"] == 1
        assert stats.errors_by_severity["medium"] == 1
        assert stats.consecutive_errors == 1
        assert stats.max_consecutive_errors == 1
        assert stats.last_error_time is not None
    
    def test_record_multiple_errors(self):
        """Test recording multiple errors."""
        stats = ErrorStats()
        stats.record_error("Error1", ErrorSeverity.LOW)
        stats.record_error("Error2", ErrorSeverity.HIGH)
        stats.record_error("Error1", ErrorSeverity.MEDIUM)
        
        assert stats.total_errors == 3
        assert stats.errors_by_type["Error1"] == 2
        assert stats.errors_by_type["Error2"] == 1
        assert stats.consecutive_errors == 3
        assert stats.max_consecutive_errors == 3
    
    def test_reset_consecutive(self):
        """Test resetting consecutive error counter."""
        stats = ErrorStats()
        stats.record_error("TestError", ErrorSeverity.MEDIUM)
        stats.record_error("TestError", ErrorSeverity.MEDIUM)
        stats.reset_consecutive()
        
        assert stats.consecutive_errors == 0
        assert stats.max_consecutive_errors == 2
        assert stats.total_errors == 2
    
    def test_to_dict(self):
        """Test converting to dictionary."""
        stats = ErrorStats()
        stats.record_error("TestError", ErrorSeverity.MEDIUM)
        
        result = stats.to_dict()
        assert "total_errors" in result
        assert "errors_by_type" in result
        assert "errors_by_severity" in result
        assert result["total_errors"] == 1


class TestVeriTradeError:
    """Test VeriTradeError base class."""
    
    def test_basic_error(self):
        """Test creating a basic error."""
        error = VeriTradeError("Test error message")
        
        assert error.message == "Test error message"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.original_error is None
        assert error.context == {}
        assert error.timestamp is not None
    
    def test_error_with_context(self):
        """Test creating error with context."""
        error = VeriTradeError(
            "Test error",
            severity=ErrorSeverity.HIGH,
            context={"key": "value"}
        )
        
        assert error.severity == ErrorSeverity.HIGH
        assert error.context["key"] == "value"
    
    def test_error_with_original(self):
        """Test creating error with original exception."""
        original = ValueError("Original error")
        error = VeriTradeError("Wrapper error", original_error=original)
        
        assert error.original_error is original
        assert str(error.original_error) == "Original error"
    
    def test_to_dict(self):
        """Test converting error to dictionary."""
        error = VeriTradeError("Test error", context={"test": "data"})
        result = error.to_dict()
        
        assert result["type"] == "VeriTradeError"
        assert result["message"] == "Test error"
        assert result["severity"] == "medium"
        assert result["context"]["test"] == "data"


class TestMT5ConnectionError:
    """Test MT5ConnectionError."""
    
    def test_mt5_connection_error(self):
        """Test MT5 connection error creation."""
        error = MT5ConnectionError("Failed to connect to MT5")
        
        assert error.severity == ErrorSeverity.HIGH
        assert error.context["component"] == "mt5_connection"
        assert error.message == "Failed to connect to MT5"


class TestConfigurationError:
    """Test ConfigurationError."""
    
    def test_configuration_error(self):
        """Test configuration error creation."""
        error = ConfigurationError("Invalid config", config_key="mt5.login")
        
        assert error.severity == ErrorSeverity.CRITICAL
        assert error.context["component"] == "configuration"
        assert error.context["config_key"] == "mt5.login"


class TestErrorHandler:
    """Test ErrorHandler class."""
    
    def test_initialization(self):
        """Test error handler initialization."""
        handler = ErrorHandler()
        
        assert handler.stats is not None
        assert handler.logger is not None
        assert len(handler.error_handlers) > 0
    
    def test_handle_mt5_connection_error(self):
        """Test handling MT5 connection error."""
        handler = ErrorHandler()
        error = MT5ConnectionError("Connection failed")
        
        action = handler.handle_error(error)
        
        assert action.action_type == RecoveryActionType.RESET_CONNECTION
        assert action.retry_count == 3
        assert action.delay_seconds == 5.0
    
    def test_handle_configuration_error(self):
        """Test handling configuration error."""
        handler = ErrorHandler()
        error = ConfigurationError("Config invalid")
        
        action = handler.handle_error(error)
        
        assert action.action_type == RecoveryActionType.ABORT
    
    def test_error_stats_updated(self):
        """Test that error stats are updated when handling errors."""
        handler = ErrorHandler()
        error = MT5ConnectionError("Test error")
        
        handler.handle_error(error)
        
        assert handler.stats.total_errors == 1
        assert "MT5ConnectionError" in handler.stats.errors_by_type
    
    def test_get_stats(self):
        """Test getting error statistics."""
        handler = ErrorHandler()
        stats = handler.get_stats()
        
        assert isinstance(stats, ErrorStats)
    
    def test_reset_stats(self):
        """Test resetting error statistics."""
        handler = ErrorHandler()
        error = MT5ConnectionError("Test error")
        
        handler.handle_error(error)
        handler.reset_stats()
        
        assert handler.stats.total_errors == 0
        assert handler.stats.consecutive_errors == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
