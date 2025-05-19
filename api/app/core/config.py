import os
from pydantic_settings import BaseSettings
from typing import Optional
from dotenv import load_dotenv
from pydantic import Field

# Load .env file explicitly
load_dotenv()
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class Settings(BaseSettings):
    PROJECT_NAME: str = "Lease Renewal System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: Optional[str] = None
    
    # Security
    SECRET_KEY: Optional[str] = None
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # External Services
    DOCUSIGN_API_KEY: Optional[str] = None
    BUILDIUM_API_KEY: Optional[str] = None
    CLICKUP_API_KEY: str = os.getenv("CLICKUP_API_KEY", "")
    CLICKUP_LIST_ID: str = os.getenv("CLICKUP_LIST_ID", "")
    
    # Email
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Google Sheets
    GOOGLE_SPREADSHEET_ID: str = os.getenv("GOOGLE_SPREADSHEET_ID", "")
   
   # In your config.py or settings module
    GOOGLE_CREDENTIALS_FILE: str = os.path.join(BASE_DIR, "lease-renewals-455210-42b85b12471e.json")
    print("GOOGLE_CREDENTIALS_FILE", GOOGLE_CREDENTIALS_FILE)
    

    class Config:
        env_file = ".env"

settings = Settings() 