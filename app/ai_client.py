import httpx
import json
import logging
from typing import Optional, Dict, Any
from .config import settings

logger = logging.getLogger(__name__)

class AIClient:
    def __init__(self, base_url: Optional[str] = None):
        cleaned = (base_url or settings.ai_api_url).strip().rstrip("/")
        if cleaned.endswith("/v1"):
            cleaned = cleaned[:-3]
        self.base_url = cleaned
        self.timeout = settings.ai_api_timeout

    async def check_status(self) -> Dict[str, Any]:
        """Checks if the local AI server is online (/v1/models or /api/status)."""
        try:
            async with httpx.AsyncClient(timeout=0.8) as client:
                res = await client.get(f"{self.base_url}/api/status")
                if res.status_code == 200:
                    data = res.json()
                    return {
                        "online": True,
                        "controller_ready": data.get("controller_ready", True),
                        "url": self.base_url,
                        "detail": "Local AI connected successfully",
                    }
        except Exception:
            pass

        try:
            async with httpx.AsyncClient(timeout=0.8) as client:
                res = await client.get(f"{self.base_url}/v1/models")
                if res.status_code == 200:
                    return {
                        "online": True,
                        "controller_ready": True,
                        "url": self.base_url,
                        "detail": "Local AI connected successfully",
                    }
        except Exception:
            pass

        return {
            "online": False,
            "controller_ready": False,
            "url": self.base_url,
            "detail": f"API at {self.base_url} is unreachable. Please verify your connection or API status.",
        }

    async def send_chat(self, prompt: str) -> str:
        """Sends a prompt to /v1/chat/completions with fallback to /api/chat."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            openai_payload = {
                "model": "local-model",
                "messages": [{"role": "user", "content": prompt}],
            }
            res = await client.post(f"{self.base_url}/v1/chat/completions", json=openai_payload)
            if res.status_code == 200:
                data = res.json()
                return data["choices"][0]["message"]["content"]

            if res.status_code == 404:
                legacy_res = await client.post(f"{self.base_url}/api/chat", json={"message": prompt})
                if legacy_res.status_code != 200:
                    raise RuntimeError(f"Local AI returned status {legacy_res.status_code}: {legacy_res.text}")
                return legacy_res.json().get("response", "")

            raise RuntimeError(f"Local AI returned status {res.status_code}: {res.text}")

ai_client = AIClient()
