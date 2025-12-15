"""
Application settings and configuration.

Uses Pydantic BaseSettings to manage environment variables and configuration
for the Fair Hiring Network application.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """
    Central configuration for the Fair Hiring Network application.
    
    All settings can be overridden via environment variables or .env file.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # P3 / Zynd Network Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    P3_REGISTRY_URL: str = Field(
        default="https://registry.p3ai.network",
        description="URL for the P3 AI Agent registry service",
    )
    
    P3_MQTT_BROKER_URL: str = Field(
        default="mqtts://mqtt.p3ai.network:8883",
        description="URL for the P3 MQTT broker for agent messaging",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Developer Agent Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    DEVELOPER_IDENTITY_CREDENTIAL_PATH: str = Field(
        default="./credentials/developer_identity_credential.json",
        description="Path to the developer agent's identity credential file",
    )
    
    DEVELOPER_SECRET_SEED: str = Field(
        default="developer_secret_seed_change_in_production",
        description="Secret seed for the developer agent",
    )
    
    DEVELOPER_AGENT_NAME: str = Field(
        default="FairHiring_DeveloperAgent",
        description="Human-readable name for the developer agent",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Employer Agent Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    EMPLOYER_IDENTITY_CREDENTIAL_PATH: str = Field(
        default="./credentials/employer_identity_credential.json",
        description="Path to the employer agent's identity credential file",
    )
    
    EMPLOYER_SECRET_SEED: str = Field(
        default="employer_secret_seed_change_in_production",
        description="Secret seed for the employer agent",
    )
    
    EMPLOYER_AGENT_NAME: str = Field(
        default="FairHiring_EmployerAgent",
        description="Human-readable name for the employer agent",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Verifier Agent Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    VERIFIER_IDENTITY_CREDENTIAL_PATH: str = Field(
        default="./credentials/verifier_identity_credential.json",
        description="Path to the verifier agent's identity credential file",
    )
    
    VERIFIER_SECRET_SEED: str = Field(
        default="verifier_secret_seed_change_in_production",
        description="Secret seed for the verifier agent",
    )
    
    VERIFIER_AGENT_NAME: str = Field(
        default="FairHiring_VerifierAgent",
        description="Human-readable name for the verifier agent",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Messaging Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    MESSAGE_HISTORY_LIMIT: int = Field(
        default=100,
        description="Maximum number of messages to keep in history per agent",
    )
    
    AUTO_RECONNECT: bool = Field(
        default=True,
        description="Whether agents should automatically reconnect on connection loss",
    )
    
    DEFAULT_OUTBOX_TOPIC: Optional[str] = Field(
        default=None,
        description="Default MQTT topic for outgoing messages",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # LLM / Embeddings Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    # Google Gemini API (primary)
    GOOGLE_API_KEY: Optional[str] = Field(
        default=None,
        description="Google API key for Gemini LLM and embeddings",
    )
    
    # OpenAI API (fallback/alternative)
    OPENAI_API_KEY: Optional[str] = Field(
        default=None,
        description="OpenAI API key for LLM and embeddings (fallback)",
    )
    
    EMBEDDING_MODEL: str = Field(
        default="text-embedding-004",
        description="Model to use for text embeddings (Gemini: text-embedding-004)",
    )
    
    LLM_MODEL: str = Field(
        default="gemini-1.5-flash",
        description="LLM model for skill extraction and analysis",
    )
    
    LLM_TEMPERATURE: float = Field(
        default=0.0,
        description="Temperature for LLM responses",
    )
    
    LLM_PROVIDER: str = Field(
        default="gemini",
        description="LLM provider to use: 'gemini' or 'openai'",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Audit Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    AUDIT_LOG_PATH: str = Field(
        default="./audit/events.jsonl",
        description="Path to the append-only audit log file",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Bias Detection Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    BIAS_DISPARATE_IMPACT_THRESHOLD: float = Field(
        default=0.8,
        description="Threshold for disparate impact ratio (below this triggers warning)",
    )
    
    BIAS_SELECTION_TOP_K: int = Field(
        default=5,
        description="Number of top candidates to consider for bias metrics",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # API Configuration
    # ─────────────────────────────────────────────────────────────────────────
    
    API_HOST: str = Field(
        default="0.0.0.0",
        description="Host to bind the API server to",
    )
    
    API_PORT: int = Field(
        default=8000,
        description="Port to bind the API server to",
    )
    
    API_DEBUG: bool = Field(
        default=False,
        description="Enable debug mode for the API server",
    )
    
    API_CORS_ORIGINS: str = Field(
        default="*",
        description="Comma-separated list of allowed CORS origins",
    )
    
    # ─────────────────────────────────────────────────────────────────────────
    # Helper Properties
    # ─────────────────────────────────────────────────────────────────────────
    
    @property
    def audit_log_dir(self) -> Path:
        """Get the directory for audit logs, creating if necessary."""
        log_path = Path(self.AUDIT_LOG_PATH)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        return log_path.parent
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins into a list."""
        return [origin.strip() for origin in self.API_CORS_ORIGINS.split(",")]
    
    def ensure_credential_dirs(self) -> None:
        """Ensure all credential directories exist."""
        for path_attr in [
            self.DEVELOPER_IDENTITY_CREDENTIAL_PATH,
            self.EMPLOYER_IDENTITY_CREDENTIAL_PATH,
            self.VERIFIER_IDENTITY_CREDENTIAL_PATH,
        ]:
            path = Path(path_attr)
            path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache()
def get_settings() -> AppSettings:
    """
    Get the application settings singleton.
    
    Uses lru_cache to ensure settings are only loaded once and reused
    across the application.
    
    Returns:
        AppSettings: The application settings instance.
    """
    return AppSettings()
