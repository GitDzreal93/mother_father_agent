from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"


class LLMConfig(BaseModel):
    """Runtime LLM configuration. Designed to be supplied by the frontend so
    the user can plug in any OpenAI-compatible endpoint (DeepSeek by default)
    without restarting the backend or committing secrets to disk."""

    enabled: bool = False
    provider: str = "deepseek"
    api_key: str = ""
    base_url: str = DEFAULT_DEEPSEEK_BASE_URL
    model: str = DEFAULT_DEEPSEEK_MODEL
    temperature: float = Field(default=0.5, ge=0, le=2)
    timeout: float = Field(default=30.0, gt=0)


def is_available(config: LLMConfig | None) -> bool:
    return bool(
        config
        and config.enabled
        and config.api_key.strip()
        and config.base_url.strip()
        and config.model.strip()
    )


def chat_json(config: LLMConfig, system: str, user: str) -> dict[str, Any] | None:
    """Call the configured LLM and return a parsed JSON object (legacy).

    Returns None on any failure. Prefer :func:`chat_json_with_error` when the
    caller wants to surface *why* the call failed.
    """
    data, _ = chat_json_with_error(config, system, user)
    return data


def chat_json_with_error(
    config: LLMConfig, system: str, user: str
) -> tuple[dict[str, Any] | None, str | None]:
    """Call the configured LLM.

    Returns ``(data, error)``:
    * config unavailable → ``(None, None)`` (not attempted, not a failure);
    * success → ``(parsed_dict, None)``;
    * attempted but failed → ``(None, error_message)`` so callers can fall back
      *and* report the reason to the user instead of failing silently.
    """
    if not is_available(config):
        return None, None
    try:
        # Imported lazily so the heuristic-only path (and the test suite) does
        # not require the openai package to be importable.
        from openai import OpenAI

        client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout,
        )
        response = client.chat.completions.create(
            model=config.model,
            temperature=config.temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
        )
        content = (response.choices[0].message.content or "").strip()
        parsed = _extract_json(content)
        if parsed is None:
            return None, "模型返回的内容无法解析为 JSON，已回退启发式。"
        return parsed, None
    except Exception as exc:  # noqa: BLE001 — any failure must degrade gracefully
        message = str(exc)
        logger.warning("LLM call to %s failed: %s", config.base_url, message)
        return None, _short_error(message)


def _extract_json(content: str) -> dict[str, Any] | None:
    try:
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass
    # Fall back to extracting the outermost {...} block for models that wrap JSON
    # in prose despite json_object mode.
    start = content.find("{")
    end = content.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(content[start : end + 1])
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None
    return None


def _short_error(message: str) -> str:
    """Reduce verbose SDK exceptions to a short, user-facing reason."""
    if "401" in message or "authentication" in message.lower():
        return "鉴权失败（401）：API Key 无效或填错。请检查 LLM 设置。"
    if "404" in message:
        return "模型或接口地址不存在（404）：检查 Base URL / Model 是否正确。"
    if "429" in message or "rate" in message.lower():
        return "请求过于频繁或额度不足（429）。"
    if "timeout" in message.lower() or "timed out" in message.lower():
        return "请求超时，请稍后重试或检查网络。"
    if "connection" in message.lower() or "name or service" in message.lower():
        return "无法连接到 API 地址，检查 Base URL 和网络。"
    if len(message) > 160:
        return message[:160] + "…"
    return message
