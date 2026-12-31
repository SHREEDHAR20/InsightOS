"""Thin OpenAI-compatible chat client.

Configuration comes entirely from environment variables.  When no API key is
configured the client is *disabled* and callers fall back to the deterministic
rule-based planner so the product still works offline.
"""
from __future__ import annotations

import json
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging_conf import get_logger

logger = get_logger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self.enabled = settings.llm_enabled
        self.base_url = settings.openai_base_url.rstrip("/")
        self.model = settings.openai_model
        self.api_key = settings.openai_api_key

    def chat(self, messages: list[dict[str, str]], json_mode: bool = False,
             temperature: float = 0.2) -> str | None:
        if not self.enabled:
            return None
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            with httpx.Client(timeout=settings.llm_timeout) as client:
                resp = client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}",
                             "Content-Type": "application/json"},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as exc:  # noqa: BLE001 - never crash the request on LLM issues
            logger.warning("LLM call failed: %s", exc)
            return None

    def chat_json(self, messages: list[dict[str, str]]) -> dict | None:
        raw = self.chat(messages, json_mode=True)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("LLM returned non-JSON payload")
            return None


llm_client = LLMClient()
