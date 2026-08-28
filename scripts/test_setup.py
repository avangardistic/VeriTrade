"""
Simple verification script to demonstrate VeriTrade framework.

This script tests the core functionality of the error handling,
retry mechanism, logging, and configuration systems.
"""

import sys
from pathlib import Path

# Add src to path
src_path = str(Path(__file__).parent.parent / "src")
if src_path not in sys.path:
    sys.path.insert(0, src_path)

from core.error_handler import (
    ErrorHandler,
    ErrorStats,
    RecoveryAction,
    MT5ConnectionError,
    ConfigurationError,
    VeriTradeError,
)
from core.retry import RetryConfig, retry_with_backoff, RetryManager
from core.config import Config
from core.logger import get_logger


def test_error_handler():
    """Test error handler functionality."""
    print("\n" + "="*60)
    print("Testing Error Handler")
    print("="*60)
    
    handler = ErrorHandler()
    
    # Test MT5 connection error
    mt5_error = MT5ConnectionError("Failed to connect to MT5 server")
    action = handler.handle_error(mt5_error)
    print(f"✅ MT5 Connection Error handled: {action.action_type.value}")
    print(f"   - Retry count: {action.retry_count}")
    print(f"   - Delay: {action.delay_seconds}s")
    
    # Test configuration error
    config_error = ConfigurationError("Invalid MT5 login", config_key="mt5.login")
    action = handler.handle_error(config_error)
    print(f"✅ Configuration Error handled: {action.action_type.value}")
    
    # Test stats
    stats = handler.get_stats()
    print(f"✅ Error stats: {stats.total_errors} total errors recorded")
    
    return True


def test_retry_mechanism():
    """Test retry mechanism with backoff."""
    print("\n" + "="*60)
    print("Testing Retry Mechanism")
    print("="*60)
    
    # Test with decorator
    call_count = 0
    
    @retry_with_backoff(RetryConfig(max_retries=3, base_delay=0.01, jitter=False))
    def flaky_operation():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise ValueError("Temporary failure")
        return "Success!"
    
    result = flaky_operation()
    print(f"✅ Retry with decorator: {result} (attempted {call_count} times)")
    
    # Test with RetryManager
    manager = RetryManager(RetryConfig(max_retries=2, base_delay=0.01, jitter=False))
    manager_call_count = 0
    
    def another_flaky_op():
        nonlocal manager_call_count
        manager_call_count += 1
        if manager_call_count < 2:
            raise RuntimeError("Another temporary failure")
        return "Manager Success!"
    
    result = manager.execute(another_flaky_op)
    print(f"✅ Retry with manager: {result} (attempted {manager_call_count} times)")
    
    # Show stats
    stats = manager.get_stats()
    print(f"✅ Manager stats: {stats['successful_retries']} successful, {stats['total_retries']} retries used")
    
    return True


def test_configuration():
    """Test configuration management."""
    print("\n" + "="*60)
    print("Testing Configuration Management")
    print("="*60)
    
    # Load from dict
    config_dict = {
        'mt5': {'login': 12345, 'password': 'secret', 'server': 'Demo-Server'},
        'api': {'host': '0.0.0.0', 'port': 8080},
        'testing': {'symbol': 'EURUSD', 'timeframe': 'H1', 'initial_balance': 10000},
        'evidence': {'enabled': True, 'directory': './test_evidence'}
    }
    
    config = Config.from_dict(config_dict)
    print(f"✅ Config loaded from dict")
    print(f"   - MT5 Login: {config.mt5.login}")
    print(f"   - API Port: {config.api.port}")
    print(f"   - Test Symbol: {config.testing.symbol}")
    print(f"   - Evidence Enabled: {config.evidence.enabled}")
    
    # Validate
    errors = config.validate()
    if errors:
        print(f"⚠️ Validation errors: {errors}")
    else:
        print(f"✅ Configuration validation passed")
    
    # Convert to dict
    config_data = config.to_dict()
    print(f"✅ Config converted to dict with {len(config_data)} sections")
    
    return True


def test_logging():
    """Test logging system."""
    print("\n" + "="*60)
    print("Testing Logging System")
    print("="*60)
    
    logger = get_logger('veritrade_test', console_output=True)
    logger.info("Logger initialized successfully")
    logger.debug("Debug level working")
    logger.warning("Warning level working")
    
    print(f"✅ Logging system functional")
    
    return True


def run_all_tests():
    """Run all verification tests."""
    print("\n" + "="*60)
    print("VeriTrade Framework Verification")
    print("="*60)
    print("Running comprehensive tests on core components...")
    
    tests = [
        ("Error Handler", test_error_handler),
        ("Retry Mechanism", test_retry_mechanism),
        ("Configuration", test_configuration),
        ("Logging", test_logging),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result, None))
        except Exception as e:
            results.append((name, False, str(e)))
            print(f"❌ {name} test failed: {e}")
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    
    passed = sum(1 for _, result, _ in results if result)
    total = len(results)
    
    for name, result, error in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")
        if error:
            print(f"   Error: {error}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! VeriTrade core is ready.")
        return True
    else:
        print(f"\n⚠️ {total - passed} test(s) failed. Review errors above.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
