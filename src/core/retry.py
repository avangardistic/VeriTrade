"""
Retry Mechanism with Exponential Backoff

Provides automatic retry functionality for transient failures.
"""

import time
import random
from typing import Callable, Any, Optional, Tuple
from functools import wraps
from dataclasses import dataclass


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    jitter_factor: float = 0.1
    retryable_exceptions: Tuple[type, ...] = (Exception,)
    
    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay for a given attempt number.
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        # Exponential backoff
        delay = self.base_delay * (self.exponential_base ** attempt)
        
        # Cap at max delay
        delay = min(delay, self.max_delay)
        
        # Add jitter if enabled
        if self.jitter:
            jitter_range = delay * self.jitter_factor
            delay += random.uniform(-jitter_range, jitter_range)
        
        # Ensure non-negative delay
        return max(0.0, delay)


def retry_with_backoff(
    config: Optional[RetryConfig] = None,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
    on_failure: Optional[Callable[[Exception, int], None]] = None
):
    """
    Decorator for automatic retry with exponential backoff.
    
    Args:
        config: Retry configuration
        on_retry: Callback called before each retry (attempt, exception, delay)
        on_failure: Callback called when all retries exhausted (exception, total_attempts)
        
    Returns:
        Decorated function
        
    Example:
        @retry_with_backoff(RetryConfig(max_retries=5, base_delay=0.5))
        def flaky_operation():
            # Operation that might fail
            pass
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(config.max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    last_exception = e
                    
                    # If this was the last attempt, break
                    if attempt == config.max_retries:
                        break
                    
                    # Calculate delay
                    delay = config.get_delay(attempt)
                    
                    # Call retry callback if provided
                    if on_retry:
                        on_retry(attempt, e, delay)
                    
                    # Wait before retrying
                    time.sleep(delay)
            
            # All retries exhausted
            if on_failure:
                on_failure(last_exception, config.max_retries + 1)
            
            raise last_exception
        
        return wrapper
    return decorator


class RetryManager:
    """
    Manager for retry operations with statistics tracking.
    
    Provides programmatic retry control and metrics.
    """
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self.total_retries = 0
        self.successful_retries = 0
        self.failed_retries = 0
    
    def execute(
        self,
        func: Callable,
        *args,
        on_retry: Optional[Callable[[int, Exception, float], None]] = None,
        on_success: Optional[Callable[[Any, int], None]] = None,
        on_failure: Optional[Callable[[Exception, int], None]] = None,
        **kwargs
    ) -> Any:
        """
        Execute a function with retry logic.
        
        Args:
            func: Function to execute
            *args: Positional arguments for func
            on_retry: Callback before each retry
            on_success: Callback on successful execution
            on_failure: Callback on final failure
            **kwargs: Keyword arguments for func
            
        Returns:
            Result of func
            
        Raises:
            Exception: The last exception if all retries fail
        """
        last_exception = None
        
        for attempt in range(self.config.max_retries + 1):
            try:
                result = func(*args, **kwargs)
                
                # Success!
                self.successful_retries += 1
                if attempt > 0:
                    self.total_retries += attempt
                
                if on_success:
                    on_success(result, attempt + 1)
                
                return result
                
            except self.config.retryable_exceptions as e:
                last_exception = e
                
                # If this was the last attempt, break
                if attempt == self.config.max_retries:
                    break
                
                # Calculate delay
                delay = self.config.get_delay(attempt)
                
                # Call retry callback if provided
                if on_retry:
                    on_retry(attempt, e, delay)
                
                # Wait before retrying
                time.sleep(delay)
        
        # All retries exhausted
        self.failed_retries += 1
        
        if on_failure:
            on_failure(last_exception, self.config.max_retries + 1)
        
        raise last_exception
    
    def get_stats(self) -> dict:
        """Get retry statistics."""
        return {
            "total_retries": self.total_retries,
            "successful_retries": self.successful_retries,
            "failed_retries": self.failed_retries,
            "success_rate": (
                self.successful_retries / (self.successful_retries + self.failed_retries)
                if (self.successful_retries + self.failed_retries) > 0
                else 0.0
            ),
        }
    
    def reset_stats(self):
        """Reset statistics."""
        self.total_retries = 0
        self.successful_retries = 0
        self.failed_retries = 0
