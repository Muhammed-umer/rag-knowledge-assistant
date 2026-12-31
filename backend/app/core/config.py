"""Application Configuration Settings"""
import json
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Environment
    ENVIRONMENT: str = "development"
    CLERK_SECRET_KEY: str = ""
    CLERK_JWT_KEY: str = ""
    CLERK_AUTHORIZED_PARTIES: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:3000"]

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "rag-documents"

    # Google Gemini Embeddings
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSION: int = Field(default=768, ge=768, le=768)

    # OpenRouter Generation
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_MODEL: str = "nvidia/nemotron-3-ultra:free"
    GENERATION_TEMPERATURE: float = 0.2
    MAX_OUTPUT_TOKENS: int = 1500
    MAX_CONVERSATION_HISTORY: int = 10

    # RAG Ingestion & Retrieval Configuration
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.50

    # Upload constraints
    MAX_FILE_SIZE_MB: int = 25
    ALLOWED_MIME_TYPES: List[str] = ["application/pdf"]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @property
    def is_supabase_configured(self) -> bool:
        return bool(self.SUPABASE_URL and self.SUPABASE_SERVICE_ROLE_KEY and 
                    "your-project" not in self.SUPABASE_URL and 
                    "your-supabase" not in self.SUPABASE_SERVICE_ROLE_KEY)

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY and "your-gemini" not in self.GEMINI_API_KEY)

    @property
    def is_openrouter_configured(self) -> bool:
        return bool(self.OPENROUTER_API_KEY and "your-openrouter" not in self.OPENROUTER_API_KEY)


settings = Settings()
