import os
import sys
from pydantic import BaseModel

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

class Settings(BaseModel):
    app_name: str = "DevGym AI"
    app_version: str = "2.0.0"
    # Port for DevGym AI
    port: int = 8080
    host: str = "127.0.0.1"
    
    # URL to existing AI-API
    ai_api_url: str = os.getenv("AI_API_URL", "http://127.0.0.1:5050")
    ai_api_timeout: float = 120.0
    
    # Database
    db_path: str = os.path.join(BASE_DIR, "data", "trainer.db")

settings = Settings()
