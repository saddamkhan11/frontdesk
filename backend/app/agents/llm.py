"""Thin wrapper around the Groq API with retry + backoff for rate limits.

Groq's free tier allows only a limited number of requests/tokens per minute.
When we hit the limit Groq answers HTTP 429. Instead of crashing we wait
(1s, 2s, 4s... or what Groq's `retry-after` header says) and try again.
"""
import logging
import time
from functools import lru_cache

from ..config import get_settings

log = logging.getLogger("uvicorn.error")  # shows up in the uvicorn console


class LLMBusyError(Exception):
    """Raised when Groq is still rate-limiting after all retries."""


@lru_cache
def _client():
    from groq import Groq

    key = get_settings().groq_api_key
    if not key:
        raise LLMBusyError("GROQ_API_KEY is not set in backend/.env")
    # max_retries=0: we do our own retries below so the logic is visible.
    return Groq(api_key=key, max_retries=0, timeout=60)


def chat(messages: list[dict], tools: list[dict] | None = None, json_mode: bool = False,
         attempts: int = 4):
    """One LLM call. Returns the Groq message object (has .content and .tool_calls)."""
    from groq import APIConnectionError, InternalServerError, RateLimitError

    kwargs = {"model": get_settings().groq_model, "messages": messages, "temperature": 0.1}
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = "auto"
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    for attempt in range(attempts):
        try:
            return _client().chat.completions.create(**kwargs).choices[0].message
        except RateLimitError as e:
            if attempt == attempts - 1:
                break
            retry_after = e.response.headers.get("retry-after") if e.response is not None else None
            wait = min(float(retry_after) if retry_after else 2 ** attempt, 20)  # backoff, capped
            log.warning("Groq rate limit hit; retrying in %.0fs (attempt %d/%d)", wait, attempt + 1, attempts)
            time.sleep(wait)
        except (APIConnectionError, InternalServerError):
            if attempt == attempts - 1:
                break
            time.sleep(2 ** attempt)
    raise LLMBusyError("The AI service is busy right now (rate limit). Please try again in a minute.")
