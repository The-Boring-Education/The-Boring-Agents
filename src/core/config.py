"""
Configuration management for The Boring Agents.

This module provides a Pydantic-based configuration class that uses
the EnvironmentManager for loading and validating environment variables.
"""

import os
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core.env import get_env_manager
from src.core.env import validate_api_keys as env_validate_api_keys


class Config(BaseSettings):
    """Configuration settings for The Boring Agents application."""

    # Pydantic v2 settings
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # ignore unknown env keys like AGENTS_API_HOST, AGENTS_API_PORT
    )

    # API Keys
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    gemini_api_key: Optional[str] = Field(default=None, env="GEMINI_API_KEY")

    # Application Settings
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    output_dir: str = Field(default="./output", env="OUTPUT_DIR")
    temp_dir: str = Field(default="./temp", env="TEMP_DIR")

    # Content Generation Settings
    default_llm_provider: str = Field(
        default="openai", env="DEFAULT_LLM_PROVIDER"
    )
    default_model: str = Field(default="gpt-4o-mini", env="DEFAULT_MODEL")
    max_tokens: int = Field(default=4000, env="MAX_TOKENS")
    temperature: float = Field(default=0.8, env="TEMPERATURE")
    max_context_length: int = Field(default=16000, env="MAX_CONTEXT_LENGTH")

    # API Configuration
    environment: str = Field(default="dev", env="ENVIRONMENT")  # local, dev, or prod
    local_api_base_url: str = Field(
        default="http://localhost:3000", env="LOCAL_API_BASE_URL"
    )
    dev_api_base_url: str = Field(
        default="https://tbe-dev-git-development-tbe.vercel.app", env="DEV_API_BASE_URL"
    )
    prod_api_base_url: str = Field(
        default="https://www.theboringeducation.com", env="PROD_API_BASE_URL"
    )
    # Shared with TBE-Web's ADMIN_SECRET; sent on content pushes. No default: a
    # guessable fallback would also unlock TBE-Web's admin routes.
    admin_secret: Optional[str] = Field(default=None, env="ADMIN_SECRET")
    # Required on every inbound generation/session request (x-agents-api-key).
    agents_api_key: Optional[str] = Field(default=None, env="AGENTS_API_KEY")
    # Comma-separated browser origins; empty means no cross-origin browser access.
    cors_allowed_origins: str = Field(default="", env="CORS_ALLOWED_ORIGINS")

    @property
    def api_base_url(self) -> str:
        """Get the appropriate API base URL based on environment."""
        return self.get_api_base_url()

    def get_api_base_url(self, environment: Optional[str] = None) -> str:
        """Get the API base URL for a given environment (defaults to configured env)."""
        env = environment or self.environment
        url_map = {
            "local": self.local_api_base_url,
            "dev": self.dev_api_base_url,
            "prod": self.prod_api_base_url,
        }
        return url_map.get(env, self.dev_api_base_url)

    @property
    def cors_origins(self) -> list[str]:
        """Browser origins allowed to call the API directly."""
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    def require_admin_secret(self) -> str:
        """The secret for pushing content to TBE-Web; raises when it is not configured."""
        if not self.admin_secret:
            raise RuntimeError("ADMIN_SECRET is not configured; cannot push to TBE-Web")
        return self.admin_secret

    @property
    def api_v1_url(self) -> str:
        """Get the API v1 URL with /api/v1 suffix."""
        return f"{self.api_base_url}/api/v1"

    def __init__(self, **kwargs):
        """
        Initialize configuration.

        Environment variables are loaded via EnvironmentManager before
        Pydantic processes them.
        """
        # Ensure environment is loaded first
        env_manager = get_env_manager()

        # Log environment summary on first initialization
        if not hasattr(Config, "_initialized"):
            env_manager.log_summary()
            Config._initialized = True

        # Initialize Pydantic settings
        super().__init__(**kwargs)

        # Create directories if they don't exist
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.temp_dir, exist_ok=True)

    def validate_api_keys(self) -> bool:
        """
        Validate that at least one API key is configured.

        Uses the EnvironmentManager for validation with proper logging.
        """
        return env_validate_api_keys()

    def get_llm_api_key(self, provider: str) -> Optional[str]:
        """Return configured API key for the requested LLM provider."""
        provider_name = provider.strip().lower()
        provider_key_map = {
            "openai": self.openai_api_key,
            "gemini": self.gemini_api_key,
        }
        return provider_key_map.get(provider_name)

    def resolve_llm_provider(self, provider: Optional[str] = None) -> str:
        """Resolve provider with fallback to configured default provider."""
        return (provider or self.default_llm_provider).strip().lower()


# Global configuration instance
# This is initialized lazily to ensure environment is loaded first
_config: Optional[Config] = None


def get_config() -> Config:
    """
    Get the global configuration instance.

    This function ensures the config is initialized after environment
    variables are loaded, providing proper initialization order.

    Returns:
        Config instance
    """
    global _config
    if _config is None:
        _config = Config()
    return _config


# For backward compatibility, provide direct access
# But prefer using get_config() for better control
config = get_config()
