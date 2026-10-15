import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    # Application Environment
    APP_ENV: str = Field(default="development")
    LOG_LEVEL: str = Field(default="INFO")
    APP_PORT: int = Field(default=8000)
    APP_HOST: str = Field(default="0.0.0.0")

    # PostgreSQL Database URL
    DATABASE_URL: str = Field(
        default="postgresql+psycopg2://postgres@localhost:5432/bizcrew_db"
    )
    APP_DB_USER: str = Field(default="bizcrew_app")
    APP_DB_PASSWORD: str = Field(default="")
    APP_DATABASE_URL: str = Field(default="")

    # LLM Reasoning Layer (GLM-5.3-Flash)
    LLM_MODE: str = Field(default="mock")  # "mock" | "live"
    GLM_API_KEY: str = Field(default="")
    GLM_API_BASE_URL: str = Field(default="https://api.example.com/v1")
    GLM_MODEL: str = Field(default="glm-5.3-flash")
    LLM_TEMPERATURE: float = Field(default=0.0)
    LLM_TIMEOUT_SECONDS: int = Field(default=30)
    LLM_TOKEN_BUDGET_PER_WORKFLOW: int = Field(default=16384)

    # Sandbox SMTP / Mailpit
    SMTP_HOST: str = Field(default="localhost")
    SMTP_PORT: int = Field(default=1025)
    SMTP_USER: str = Field(default="")
    SMTP_PASSWORD: str = Field(default="")
    SMTP_FROM_EMAIL: str = Field(default="no-reply@bizcrew.local")

    # Meta Platform (Instagram & Facebook)
    META_ACCESS_TOKEN: str = Field(default="")
    META_API_VERSION: str = Field(default="v19.0")
    INSTAGRAM_ACCOUNT_ID: str = Field(default="")
    FACEBOOK_PAGE_ID: str = Field(default="")

    # WhatsApp Business Platform
    WHATSAPP_TOKEN: str = Field(default="")
    WHATSAPP_PHONE_NUMBER_ID: str = Field(default="")
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = Field(default="")
    WHATSAPP_API_VERSION: str = Field(default="v19.0")

    # External Simulators
    SIMULATOR_WHATSAPP_ENABLED: bool = Field(default=True)
    SIMULATOR_WHATSAPP_FAILURE_RATE: float = Field(default=0.0)
    SIMULATOR_META_ENABLED: bool = Field(default=True)
    SIMULATOR_META_FAILURE_RATE: float = Field(default=0.0)
    SIMULATOR_SUPPLIER_ENABLED: bool = Field(default=True)
    SIMULATOR_SUPPLIER_FAILURE_RATE: float = Field(default=0.0)

    # Security & Tenant Isolation
    APP_SECRET_KEY: str = Field(default="change_this_to_a_secure_random_string")
    TENANT_ENFORCE_ISOLATION: bool = Field(default=True)

    # Workflows & Recovery Budgets
    MAX_VALIDATION_ATTEMPTS: int = Field(default=2)
    MAX_TASK_RETRIES: int = Field(default=3)
    MAX_WORKFLOW_REPLANS: int = Field(default=1)
    MAX_WORKFLOW_TASKS: int = Field(default=25)
    WORKFLOW_RUNTIME: str = Field(default="legacy")  # "legacy" | "langgraph"

    # Voice Conversational Channel Settings
    VOICE_STT_MODEL: str = Field(default="base")
    VOICE_TTS_TIMEOUT: float = Field(default=5.0)
    VOICE_MAX_AUDIO_BYTES: int = Field(default=10 * 1024 * 1024)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
