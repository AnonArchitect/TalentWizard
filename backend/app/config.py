"""
Configuration management using pydantic-settings for AI Sourcer MVP.
Loads environment variables with validation and type conversion.
"""

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application Settings
    app_name: str = "AI Sourcer API"
    app_version: str = "0.1.0"
    debug: bool = Field(default=False, description="Enable debug mode")
    
    # Server Configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    
    # Database Configuration (Supabase PostgreSQL)
    database_url: str = Field(..., description="PostgreSQL connection URL")
    supabase_url: str = Field(..., description="Supabase project URL")
    supabase_key: str = Field(..., description="Supabase anon key")
    supabase_service_key: str = Field(..., description="Supabase service role key")
    
    # External API Keys
    github_token: str = Field(..., description="GitHub personal access token")
    google_api_key: str = Field(..., description="Google Custom Search API key")
    google_cse_id: str = Field(..., description="Google Custom Search Engine ID")
    openai_api_key: str = Field(..., description="OpenAI API key")
    
    # Rate Limiting & Performance
    max_candidates_per_search: int = Field(default=200, description="Maximum candidates per search")
    github_rate_limit_per_hour: int = Field(default=5000, description="GitHub API rate limit")
    openai_max_tokens: int = Field(default=300, description="OpenAI response max tokens")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(default="json", description="Log format (json|text)")
    
    @validator("database_url")
    def validate_database_url(cls, v):
        """Ensure database URL is provided and properly formatted."""
        if not v:
            raise ValueError("Database URL is required")
        if not v.startswith(("postgresql://", "postgres://")):
            raise ValueError("Database URL must be a PostgreSQL connection string")
        return v
    
    @validator("log_level")
    def validate_log_level(cls, v):
        """Validate logging level."""
        valid_levels = ["TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Log level must be one of: {', '.join(valid_levels)}")
        return v.upper()


# Global settings instance
settings = Settings()