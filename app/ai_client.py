import logging
from typing import Any, Dict, Optional
import httpx

from .ai_config import AIConfig, PROVIDER_GEMINI, PROVIDER_LOCAL, PROVIDER_OPENAI
from .config import settings

logger = logging.getLogger(__name__)


def _clean_base_url(url: str, fallback: str) -> str:
    cleaned = (url or fallback).strip().rstrip("/")
    if cleaned.endswith("/v1"):
        cleaned = cleaned[:-3]
    return cleaned


class AIClient:
    def __init__(self, base_url: Optional[str] = None):
        self._explicit_base_url = base_url
        self.timeout = settings.ai_api_timeout
        self.config = AIConfig.load()

    def reload_config(self) -> AIConfig:
        self.config = AIConfig.load()
        return self.config

    @property
    def base_url(self) -> str:
        raw = self._explicit_base_url or self.config.base_url or settings.ai_api_url
        return _clean_base_url(raw, settings.ai_api_url)

    async def check_status(self) -> Dict[str, Any]:
        """Checks status of the configured AI provider without burning paid tokens."""
        cfg = self.reload_config()

        if cfg.provider_type == PROVIDER_OPENAI:
            if cfg.is_configured():
                return {
                    "online": True,
                    "controller_ready": True,
                    "url": self.base_url,
                    "model": cfg.model or "gpt-4o-mini",
                    "detail": f"OpenAI Compatible ({cfg.model or 'gpt-4o-mini'})",
                }
            return {
                "online": False,
                "controller_ready": False,
                "url": self.base_url,
                "detail": "API Key is not configured.",
            }

        if cfg.provider_type == PROVIDER_GEMINI:
            if cfg.is_configured():
                return {
                    "online": True,
                    "controller_ready": True,
                    "url": "https://generativelanguage.googleapis.com",
                    "model": cfg.model or "gemini-1.5-flash",
                    "detail": f"Google Gemini ({cfg.model or 'gemini-1.5-flash'})",
                }
            return {
                "online": False,
                "controller_ready": False,
                "url": "",
                "detail": "Gemini API Key is not configured.",
            }

        # PROVIDER_LOCAL
        url = self.base_url
        try:
            async with httpx.AsyncClient(timeout=0.8) as client:
                res = await client.get(f"{url}/v1/models")
                if res.status_code == 200:
                    return {
                        "online": True,
                        "controller_ready": True,
                        "url": url,
                        "model": cfg.model or "local-model",
                        "detail": "Local AI connected successfully",
                    }
        except Exception:
            pass

        try:
            async with httpx.AsyncClient(timeout=0.8) as client:
                res = await client.get(f"{url}/api/status")
                if res.status_code == 200:
                    data = res.json()
                    return {
                        "online": True,
                        "controller_ready": data.get("controller_ready", True),
                        "url": url,
                        "model": cfg.model or "local-model",
                        "detail": "Local AI connected successfully",
                    }
        except Exception:
            pass

        return {
            "online": False,
            "controller_ready": False,
            "url": url,
            "detail": f"Local AI at {url} is unreachable.",
        }

    async def test_connection(self, cfg: Optional[AIConfig] = None) -> tuple[bool, str]:
        """Actively tests the given (or current) AI configuration."""
        target = cfg or self.reload_config()

        if target.provider_type == PROVIDER_LOCAL:
            url = _clean_base_url(target.base_url, settings.ai_api_url)
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    res = await client.get(f"{url}/v1/models")
                    if res.status_code == 200:
                        return True, f"Connected to Local AI at {url}"
            except Exception:
                pass
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    res = await client.get(f"{url}/api/status")
                    if res.status_code == 200 and res.json().get("status") == "ok":
                        return True, f"Connected to Local AI at {url}"
            except Exception as e:
                return False, f"Cannot reach Local AI at {url}: {e}"
            return False, f"Local AI at {url} did not respond as expected."

        if target.provider_type == PROVIDER_OPENAI:
            url = _clean_base_url(target.base_url, "https://api.openai.com")
            model = target.model or "gpt-4o-mini"
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    res = await client.post(
                        f"{url}/v1/chat/completions",
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {target.api_key}",
                        },
                        json={
                            "model": model,
                            "messages": [{"role": "user", "content": "Reply with: OK"}],
                            "max_tokens": 10,
                        },
                    )
                    if res.status_code == 200:
                        return True, f"Connected to {url} ({model})"
                    return False, f"API error {res.status_code}: {res.text[:200]}"
            except Exception as e:
                return False, f"Connection failed: {e}"

        if target.provider_type == PROVIDER_GEMINI:
            model = target.model or "gemini-1.5-flash"
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    res = await client.post(
                        endpoint,
                        params={"key": target.api_key},
                        json={"contents": [{"parts": [{"text": "Reply with: OK"}]}]},
                    )
                    if res.status_code == 200:
                        return True, f"Connected to Google Gemini ({model})"
                    return False, f"Gemini error {res.status_code}: {res.text[:200]}"
            except Exception as e:
                return False, f"Connection failed: {e}"

        return False, f"Unknown provider: {target.provider_type}"

    async def send_chat(self, prompt: str) -> str:
        """Sends a prompt to the configured AI provider and returns text."""
        cfg = self.reload_config()

        if cfg.provider_type == PROVIDER_OPENAI:
            url = _clean_base_url(cfg.base_url, "https://api.openai.com")
            model = cfg.model or "gpt-4o-mini"
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(
                    f"{url}/v1/chat/completions",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {cfg.api_key}",
                    },
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.2,
                    },
                )
                if res.status_code != 200:
                    raise RuntimeError(f"API returned status {res.status_code}: {res.text}")
                return res.json()["choices"][0]["message"]["content"]

        if cfg.provider_type == PROVIDER_GEMINI:
            model = cfg.model or "gemini-1.5-flash"
            endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                res = await client.post(
                    endpoint,
                    params={"key": cfg.api_key},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                if res.status_code != 200:
                    raise RuntimeError(f"Gemini returned status {res.status_code}: {res.text}")
                data = res.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]

        # PROVIDER_LOCAL
        url = self.base_url
        model = cfg.model or "local-model"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            openai_payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
            }
            res = await client.post(f"{url}/v1/chat/completions", json=openai_payload)
            if res.status_code == 200:
                return res.json()["choices"][0]["message"]["content"]

            if res.status_code == 404:
                legacy_res = await client.post(f"{url}/api/chat", json={"message": prompt})
                if legacy_res.status_code != 200:
                    raise RuntimeError(f"Local AI returned status {legacy_res.status_code}: {legacy_res.text}")
                return legacy_res.json().get("response", "")

            raise RuntimeError(f"Local AI returned status {res.status_code}: {res.text}")


ai_client = AIClient()
