"""
Configuration Management System for VeriTrade

Provides YAML-based configuration with environment variable overrides.
"""

import os
from typing import Optional, Dict, Any, List
from pathlib import Path
from dataclasses import dataclass, field
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class MT5Config(BaseModel):
    """MetaTrader 5 configuration."""
    login: int = Field(default=0, description="MT5 account login")
    password: str = Field(default="", description="MT5 account password")
    server: str = Field(default="", description="MT5 server name")
    path: Optional[str] = Field(default=None, description="Path to terminal64.exe")
    timeout: int = Field(default=30, description="Connection timeout in seconds")


class APIConfig(BaseModel):
    """API server configuration."""
    host: str = Field(default="0.0.0.0", description="Host to bind to")
    port: int = Field(default=8080, description="Port to listen on")
    api_key: Optional[str] = Field(default=None, description="API key for authentication")
    rate_limit: int = Field(default=100, description="Requests per minute")


class LoggingConfig(BaseModel):
    """Logging configuration."""
    level: str = Field(default="INFO", description="Logging level")
    format: str = Field(default="json", description="Log format (json or console)")
    file: Optional[str] = Field(default=None, description="Log file path")


class TestingConfig(BaseModel):
    """Testing configuration."""
    symbol: str = Field(default="EURUSD", description="Default test symbol")
    timeframe: str = Field(default="H1", description="Default test timeframe")
    initial_balance: float = Field(default=10000.0, description="Initial balance for testing")
    leverage: int = Field(default=100, description="Leverage for testing")


class EvidenceConfig(BaseModel):
    """Evidence collection configuration."""
    enabled: bool = Field(default=True, description="Enable evidence collection")
    directory: str = Field(default="./evidence", description="Directory to store evidence")
    screenshots: bool = Field(default=True, description="Enable screenshots")
    logs: bool = Field(default=True, description="Enable log capture")
    max_size_mb: int = Field(default=100, description="Maximum evidence size in MB")


@dataclass
class Config:
    """Main configuration container."""
    mt5: MT5Config = field(default_factory=MT5Config)
    api: APIConfig = field(default_factory=APIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    testing: TestingConfig = field(default_factory=TestingConfig)
    evidence: EvidenceConfig = field(default_factory=EvidenceConfig)
    
    @classmethod
    def from_yaml(cls, config_path: str) -> "Config":
        """Load configuration from YAML file."""
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(path, "r") as f:
            config_data = yaml.safe_load(f)
        
        return cls.from_dict(config_data or {})
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """Load configuration from dictionary."""
        config = cls()
        
        # Load MT5 config
        if "mt5" in data:
            config.mt5 = MT5Config(**data["mt5"])
        
        # Load API config
        if "api" in data:
            config.api = APIConfig(**data["api"])
        
        # Load logging config
        if "logging" in data:
            config.logging = LoggingConfig(**data["logging"])
        
        # Load testing config
        if "testing" in data:
            config.testing = TestingConfig(**data["testing"])
        
        # Load evidence config
        if "evidence" in data:
            config.evidence = EvidenceConfig(**data["evidence"])
        
        return config
    
    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        config = cls()
        
        # MT5 from env
        if os.getenv("MT5_LOGIN"):
            config.mt5.login = int(os.getenv("MT5_LOGIN", "0"))
        if os.getenv("MT5_PASSWORD"):
            config.mt5.password = os.getenv("MT5_PASSWORD", "")
        if os.getenv("MT5_SERVER"):
            config.mt5.server = os.getenv("MT5_SERVER", "")
        if os.getenv("MT5_PATH"):
            config.mt5.path = os.getenv("MT5_PATH")
        
        # API from env
        if os.getenv("VERITRADE_HOST"):
            config.api.host = os.getenv("VERITRADE_HOST", "0.0.0.0")
        if os.getenv("VERITRADE_PORT"):
            config.api.port = int(os.getenv("VERITRADE_PORT", "8080"))
        if os.getenv("VERITRADE_API_KEY"):
            config.api.api_key = os.getenv("VERITRADE_API_KEY")
        
        # Logging from env
        if os.getenv("LOG_LEVEL"):
            config.logging.level = os.getenv("LOG_LEVEL", "INFO")
        if os.getenv("LOG_FORMAT"):
            config.logging.format = os.getenv("LOG_FORMAT", "json")
        
        # Testing from env
        if os.getenv("TEST_SYMBOL"):
            config.testing.symbol = os.getenv("TEST_SYMBOL", "EURUSD")
        if os.getenv("TEST_TIMEFRAME"):
            config.testing.timeframe = os.getenv("TEST_TIMEFRAME", "H1")
        if os.getenv("TEST_INITIAL_BALANCE"):
            config.testing.initial_balance = float(os.getenv("TEST_INITIAL_BALANCE", "10000"))
        
        # Evidence from env
        if os.getenv("EVIDENCE_DIR"):
            config.evidence.directory = os.getenv("EVIDENCE_DIR", "./evidence")
        if os.getenv("SCREENSHOT_ENABLED"):
            config.evidence.screenshots = os.getenv("SCREENSHOT_ENABLED", "true").lower() == "true"
        
        return config
    
    @classmethod
    def load(
        cls,
        config_path: Optional[str] = None,
        use_env: bool = True
    ) -> "Config":
        """
        Load configuration from file and/or environment.
        
        Args:
            config_path: Path to YAML config file
            use_env: Whether to override with environment variables
            
        Returns:
            Loaded configuration
        """
        if config_path and Path(config_path).exists():
            config = cls.from_yaml(config_path)
        else:
            config = cls()
        
        # Override with environment variables if enabled
        if use_env:
            env_config = cls.from_env()
            # Merge configs (env takes precedence)
            config.mt5 = env_config.mt5
            config.api = env_config.api
            config.logging = env_config.logging
            config.testing = env_config.testing
            config.evidence = env_config.evidence
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "mt5": self.mt5.dict(),
            "api": self.api.dict(),
            "logging": self.logging.dict(),
            "testing": self.testing.dict(),
            "evidence": self.evidence.dict(),
        }
    
    def validate(self) -> List[str]:
        """
        Validate configuration and return list of errors.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Validate MT5 config
        if self.mt5.login <= 0:
            errors.append("MT5 login must be a positive integer")
        
        # Validate API config
        if not (0 < self.api.port <= 65535):
            errors.append("API port must be between 1 and 65535")
        
        # Validate testing config
        if self.testing.initial_balance <= 0:
            errors.append("Initial balance must be positive")
        
        if self.testing.leverage <= 0:
            errors.append("Leverage must be positive")
        
        # Validate evidence config
        if self.evidence.enabled:
            evidence_path = Path(self.evidence.directory)
            try:
                evidence_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                errors.append(f"Cannot create evidence directory: {e}")
        
        return errors


def load_config(
    config_path: Optional[str] = None,
    use_env: bool = True,
    validate: bool = True
) -> Config:
    """
    Load and optionally validate configuration.
    
    Args:
        config_path: Path to YAML config file
        use_env: Whether to override with environment variables
        validate: Whether to validate the configuration
        
    Returns:
        Loaded configuration
        
    Raises:
        ValueError: If validation fails and validate=True
    """
    config = Config.load(config_path, use_env)
    
    if validate:
        errors = config.validate()
        if errors:
            raise ValueError(f"Configuration validation failed: {'; '.join(errors)}")
    
    return config
