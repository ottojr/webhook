import os
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import pytz

load_dotenv()

class Settings(BaseSettings):
    # Database
    oracle_user: str = os.getenv("ORACLE_USER", "")
    oracle_password: str = os.getenv("ORACLE_PASSWORD", "")
    oracle_dsn: str = os.getenv("ORACLE_DSN", "")
    
    # Security
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "change-me-in-production")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))
    api_key: str = os.getenv("API_KEY", "")
    
    # API Settings
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "100"))
    max_content_length: int = int(os.getenv("MAX_CONTENT_LENGTH", "5242880"))
    
    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Timezone
    timezone: pytz.BaseTzInfo = pytz.timezone('America/Fortaleza')
    
    class Config:
        case_sensitive = True

settings = Settings()