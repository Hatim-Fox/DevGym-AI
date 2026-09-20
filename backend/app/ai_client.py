import httpx
import json
import logging
from typing import Optional, Dict, Any
from .config import settings

logger = logging.getLogger(__name__)

class AIClient:
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.ai_api_url
        self.timeout = settings.ai_api_timeout

    async def check_status(self) -> Dict[str, Any]:
        """Checks if the local AI-API bridge is online."""
        try:
            async with httpx.AsyncClient(timeout=0.8) as client:
                res = await client.get(f"{self.base_url}/api/status")
                if res.status_code == 200:
                    data = res.json()
                    return {
                        "online": True,
                        "controller_ready": data.get("controller_ready", True),
                        "url": self.base_url,
                        "detail": "AI-API bridge connected successfully"
                    }
        except Exception as e:
            pass
        return {
            "online": False,
            "controller_ready": False,
            "url": self.base_url,
            "detail": f"AI-API at {self.base_url} is offline. Ensure AI-API is running or start it with setup.bat."
        }

    async def send_chat(self, prompt: str) -> str:
        """Sends a prompt to the AI-API bridge /api/chat endpoint."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            payload = {"message": prompt}
            res = await client.post(f"{self.base_url}/api/chat", json=payload)
            if res.status_code != 200:
                raise RuntimeError(f"AI-API returned status {res.status_code}: {res.text}")
            data = res.json()
            return data.get("response", "")

ai_client = AIClient()
