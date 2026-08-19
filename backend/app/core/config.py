from pathlib import Path

from pydantic_settings import BaseSettings

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "AI Research Agent"
    ENVIRONMENT: str = "development"
    GEMINI_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    LLM_PRIMARY: str = "groq"
    LLM_FALLBACK: str = "gemini"
    GROQ_MODEL: str = "openai/gpt-oss-120b"

    model_config = {"env_file": _PROJECT_ROOT / ".env", "env_file_encoding": "utf-8"}

    def validate_gemini_key(self) -> str:
        if not self.GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY is not configured. "
                "Set it in your .env file."
            )
        return self.GEMINI_API_KEY

    def validate_tavily_key(self) -> str:
        if not self.TAVILY_API_KEY:
            raise ValueError(
                "TAVILY_API_KEY is not configured. "
                "Set it in your .env file."
            )
        return self.TAVILY_API_KEY

    def validate_groq_key(self) -> str:
        if not self.GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not configured. "
                "Set it in your .env file."
            )
        return self.GROQ_API_KEY


settings = Settings()
