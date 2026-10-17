"""AI provider abstraction.

Business logic never talks to a vendor SDK directly — it calls
`get_provider().text(...)` / `.json(...)` (or the legacy shims in
`ai_service`). The active provider is chosen by the AI_PROVIDER setting:
openai | anthropic | gemini | azure | ollama | local.

Every provider returns None on failure or when unconfigured, and callers
already treat None as "use the deterministic local engine", so the product
works end-to-end with zero keys and degrades gracefully mid-request.
"""

import json
import logging
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger("talentos.ai")


class AIProvider(Protocol):
    def text(self, system: str, user: str) -> str | None: ...
    def json(self, system: str, user: str) -> dict | None: ...


def _parse_json(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        # Tolerate markdown fences some models wrap JSON in
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned[4:] if cleaned.startswith("json") else cleaned
        return json.loads(cleaned)
    except (ValueError, TypeError):
        return None


class OpenAIProvider:
    def __init__(self, api_key: str | None = None, base_url: str | None = None,
                 model: str | None = None):
        self._api_key = api_key
        self._base_url = base_url
        self._model = model

    def _client(self):
        key = self._api_key if self._api_key is not None else settings.OPENAI_API_KEY
        if not key:
            return None
        try:
            from openai import OpenAI

            kwargs = {"api_key": key}
            if self._base_url:
                kwargs["base_url"] = self._base_url
            return OpenAI(**kwargs)
        except Exception:
            return None

    def _complete(self, system: str, user: str, json_mode: bool) -> str | None:
        client = self._client()
        if client is None:
            return None
        try:
            kwargs = {
                "model": self._model or settings.OPENAI_MODEL,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
                "temperature": 0.4 if json_mode else 0.6,
            }
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message.content
        except Exception:
            logger.warning("OpenAI call failed", exc_info=True)
            return None

    def text(self, system: str, user: str) -> str | None:
        return self._complete(system, user, json_mode=False)

    def json(self, system: str, user: str) -> dict | None:
        return _parse_json(self._complete(system, user, json_mode=True))


class AnthropicProvider:
    def _client(self):
        if not settings.ANTHROPIC_API_KEY:
            return None
        try:
            import anthropic

            return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        except Exception:
            return None

    def _complete(self, system: str, user: str) -> str | None:
        client = self._client()
        if client is None:
            return None
        try:
            resp = client.messages.create(
                model=settings.ANTHROPIC_MODEL,
                # current models think by default and thinking counts toward
                # max_tokens, so a small cap can truncate the JSON answer
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return "".join(b.text for b in resp.content if b.type == "text")
        except Exception:
            logger.warning("Anthropic call failed", exc_info=True)
            return None

    def text(self, system: str, user: str) -> str | None:
        return self._complete(system, user)

    def json(self, system: str, user: str) -> dict | None:
        return _parse_json(self._complete(
            system + " Respond with a single JSON object and nothing else.", user))


class GeminiProvider:
    def _complete(self, system: str, user: str, json_mode: bool) -> str | None:
        if not settings.GEMINI_API_KEY:
            return None
        try:
            from google import genai

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            config = {"system_instruction": system}
            if json_mode:
                config["response_mime_type"] = "application/json"
            resp = client.models.generate_content(
                model=settings.GEMINI_MODEL, contents=user, config=config)
            return resp.text
        except Exception:
            logger.warning("Gemini call failed", exc_info=True)
            return None

    def text(self, system: str, user: str) -> str | None:
        return self._complete(system, user, json_mode=False)

    def json(self, system: str, user: str) -> dict | None:
        return _parse_json(self._complete(system, user, json_mode=True))


class AzureOpenAIProvider(OpenAIProvider):
    """Azure OpenAI — an OpenAI-compatible endpoint with its own key/URL."""

    def _client(self):
        if not (settings.AZURE_OPENAI_API_KEY and settings.AZURE_OPENAI_ENDPOINT):
            return None
        try:
            from openai import AzureOpenAI

            return AzureOpenAI(
                api_key=settings.AZURE_OPENAI_API_KEY,
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_version="2024-06-01",
            )
        except Exception:
            return None

    def _complete(self, system: str, user: str, json_mode: bool) -> str | None:
        self._model = settings.AZURE_OPENAI_DEPLOYMENT or settings.OPENAI_MODEL
        return super()._complete(system, user, json_mode)


class OllamaProvider(OpenAIProvider):
    """Local models via Ollama's OpenAI-compatible endpoint. Fully offline —
    no API key, no data leaves the machine. Configure with OLLAMA_BASE_URL
    (default http://localhost:11434/v1) and OLLAMA_MODEL."""

    def _client(self):
        try:
            from openai import OpenAI

            # "ollama" is the conventional dummy key; Ollama ignores it.
            return OpenAI(api_key="ollama", base_url=settings.OLLAMA_BASE_URL)
        except Exception:
            return None

    def _complete(self, system: str, user: str, json_mode: bool) -> str | None:
        self._model = settings.OLLAMA_MODEL
        if json_mode:
            # Small local models follow explicit instructions better than the
            # response_format flag alone.
            system = system + " Respond ONLY with a single valid JSON object."
        return super()._complete(system, user, json_mode)


class LocalProvider:
    """No remote model. Returning None routes every caller to the built-in
    deterministic engine (rule-based JD generation, scoring, summaries)."""

    def text(self, system: str, user: str) -> str | None:
        return None

    def json(self, system: str, user: str) -> dict | None:
        return None


_PROVIDERS: dict[str, type] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "azure": AzureOpenAIProvider,
    "ollama": OllamaProvider,
    "local": LocalProvider,
}


def get_provider(name: str | None = None) -> AIProvider:
    cls = _PROVIDERS.get((name or settings.AI_PROVIDER).lower(), OpenAIProvider)
    return cls()


def available_providers() -> list[str]:
    return sorted(_PROVIDERS)
