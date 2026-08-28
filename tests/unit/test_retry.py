"""
Unit tests for retry mechanism.
"""

import pytest
import time
from src.core.retry import RetryConfig, retry_with_backoff, RetryManager


class TestRetryConfig:
    """Test RetryConfig dataclass."""
    
    def test_default_values(self):
        """Test default configuration values."""
        config = RetryConfig()
        
        assert config.max_retries == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 60.0
        assert config.exponential_base == 2.0
        assert config.jitter is True
        assert config.jitter_factor == 0.1
    
    def test_custom_values(self):
        """Test custom configuration values."""
        config = RetryConfig(
            max_retries=5,
            base_delay=0.5,
            max_delay=30.0,
            exponential_base=3.0,
            jitter=False
        )
        
        assert config.max_retries == 5
        assert config.base_delay == 0.5
        assert config.max_delay == 30.0
        assert config.exponential_base == 3.0
        assert config.jitter is False
    
    def test_get_delay_exponential(self):
        """Test exponential backoff delay calculation."""
        config = RetryConfig(base_delay=1.0, exponential_base=2.0, jitter=False)
        
        # Delay should double each attempt
        assert config.get_delay(0) == 1.0  # 1 * 2^0 = 1
        assert config.get_delay(1) == 2.0  # 1 * 2^1 = 2
        assert config.get_delay(2) == 4.0  # 1 * 2^2 = 4
        assert config.get_delay(3) == 8.0  # 1 * 2^3 = 8
    
    def test_get_delay_max_cap(self):
        """Test that delay is capped at max_delay."""
        config = RetryConfig(
            base_delay=1.0,
            max_delay=5.0,
            exponential_base=2.0,
            jitter=False
        )
        
        # Should be capped at 5.0
        assert config.get_delay(0) == 1.0
        assert config.get_delay(1) == 2.0
        assert config.get_delay(2) == 4.0
        assert config.get_delay(3) == 5.0  # Would be 8, capped at 5
        assert config.get_delay(10) == 5.0  # Still capped
    
    def test_get_delay_with_jitter(self):
        """Test delay calculation with jitter."""
        config = RetryConfig(
            base_delay=1.0,
            exponential_base=2.0,
            jitter=True,
            jitter_factor=0.1
        )
        
        # With jitter, delay should be within ±10% of base
        base_delay = config.get_delay(0)
        assert 0.9 <= base_delay <= 1.1


class TestRetryWithBackoff:
    """Test retry_with_backoff decorator."""
    
    def test_success_no_retry(self):
        """Test successful execution without retries."""
        call_count = 0
        
        @retry_with_backoff(RetryConfig(max_retries=3))
        def success_func():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = success_func()
        
        assert result == "success"
        assert call_count == 1
    
    def test_retry_on_failure(self):
        """Test retry on failure then success."""
        call_count = 0
        
        @retry_with_backoff(RetryConfig(max_retries=3, base_delay=0.01, jitter=False))
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary error")
            return "success"
        
        result = flaky_func()
        
        assert result == "success"
        assert call_count == 3
    
    def test_all_retries_exhausted(self):
        """Test when all retries are exhausted."""
        call_count = 0
        
        @retry_with_backoff(RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError, match="Always fails"):
            always_fails()
        
        assert call_count == 3  # Initial + 2 retries
    
    def test_on_retry_callback(self):
        """Test on_retry callback is called."""
        retry_events = []
        
        def on_retry(attempt, exception, delay):
            retry_events.append((attempt, type(exception).__name__, delay))
        
        @retry_with_backoff(
            RetryConfig(max_retries=2, base_delay=0.01, jitter=False),
            on_retry=on_retry
        )
        def flaky_func():
            raise ValueError("Error")
        
        with pytest.raises(ValueError):
            flaky_func()
        
        assert len(retry_events) == 2
        assert retry_events[0][0] == 0  # First retry attempt
        assert retry_events[1][0] == 1  # Second retry attempt
    
    def test_on_failure_callback(self):
        """Test on_failure callback is called."""
        failure_events = []
        
        def on_failure(exception, total_attempts):
            failure_events.append((type(exception).__name__, total_attempts))
        
        @retry_with_backoff(
            RetryConfig(max_retries=2, base_delay=0.01, jitter=False),
            on_failure=on_failure
        )
        def always_fails():
            raise ValueError("Error")
        
        with pytest.raises(ValueError):
            always_fails()
        
        assert len(failure_events) == 1
        assert failure_events[0][0] == "ValueError"
        assert failure_events[0][1] == 3  # Initial + 2 retries


class TestRetryManager:
    """Test RetryManager class."""
    
    def test_execute_success(self):
        """Test successful execution."""
        manager = RetryManager(RetryConfig(max_retries=3))
        
        def success_func():
            return "success"
        
        result = manager.execute(success_func)
        
        assert result == "success"
        stats = manager.get_stats()
        assert stats["successful_retries"] == 1
        assert stats["failed_retries"] == 0
    
    def test_execute_with_retry(self):
        """Test execution with retry."""
        manager = RetryManager(RetryConfig(max_retries=3, base_delay=0.01, jitter=False))
        call_count = 0
        
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary error")
            return "success"
        
        result = manager.execute(flaky_func)
        
        assert result == "success"
        assert call_count == 3
        stats = manager.get_stats()
        assert stats["successful_retries"] == 1
        assert stats["total_retries"] == 2
    
    def test_execute_failure(self):
        """Test execution that fails after all retries."""
        manager = RetryManager(RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
        
        def always_fails():
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError):
            manager.execute(always_fails)
        
        stats = manager.get_stats()
        assert stats["failed_retries"] == 1
        assert stats["successful_retries"] == 0
    
    def test_get_stats(self):
        """Test getting statistics."""
        manager = RetryManager()
        stats = manager.get_stats()
        
        assert "total_retries" in stats
        assert "successful_retries" in stats
        assert "failed_retries" in stats
        assert "success_rate" in stats
    
    def test_reset_stats(self):
        """Test resetting statistics."""
        manager = RetryManager(RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
        
        # Generate some stats
        def flaky_func():
            raise ValueError("Error")
        
        try:
            manager.execute(flaky_func)
        except ValueError:
            pass
        
        manager.reset_stats()
        stats = manager.get_stats()
        
        assert stats["total_retries"] == 0
        assert stats["successful_retries"] == 0
        assert stats["failed_retries"] == 0
    
    def test_callbacks(self):
        """Test success and failure callbacks."""
        manager = RetryManager(RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
        events = []
        
        def on_retry(attempt, exception, delay):
            events.append(("retry", attempt))
        
        def on_success(result, attempts):
            events.append(("success", attempts))
        
        call_count = 0
        
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Error")
            return "result"
        
        result = manager.execute(
            flaky_func,
            on_retry=on_retry,
            on_success=on_success
        )
        
        assert result == "result"
        assert ("retry", 0) in events
        assert ("success", 2) in events


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
