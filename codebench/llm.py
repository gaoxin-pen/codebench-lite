"""Minimal client for OpenAI-compatible chat completion APIs (stdlib only)."""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

PROVIDERS = {
    "deepseek": {"base_url": "https://api.deepseek.com", "key_env": "DEEPSEEK_API_KEY"},
    "openai": {"base_url": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY"},
}
RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504}


class StreamError(RuntimeError):
    """The server reported an error inside the event stream."""


def read_stream(lines) -> dict:
    """Collect an OpenAI-style server-sent event stream into one completion.

    Lines that are not ``data:`` events (blank lines, keep-alive comments) are
    skipped. Reasoning deltas are ignored; only the answer text is kept.
    Raises ConnectionError if the stream ends before a finish_reason arrives.
    """
    text, finish, usage, model = [], None, {}, None
    for raw in lines:
        line = raw.decode("utf-8", "replace").strip() if isinstance(raw, bytes) else raw.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        chunk = json.loads(data)
        if chunk.get("error"):
            raise StreamError(f"stream error: {json.dumps(chunk['error'])[:300]}")
        model = chunk.get("model") or model
        if chunk.get("usage"):
            usage = chunk["usage"]
        for choice in chunk.get("choices") or []:
            content = (choice.get("delta") or {}).get("content")
            if content:
                text.append(content)
            if choice.get("finish_reason"):
                finish = choice["finish_reason"]
    if finish is None:
        raise ConnectionError("stream ended before the response finished")
    return {"text": "".join(text), "finish_reason": finish, "usage": usage, "model": model}


def load_env_file(path) -> None:
    """Load KEY=VALUE lines into os.environ without overriding existing values."""
    path = Path(path).expanduser()
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class ChatClient:
    def __init__(self, base_url, api_key, model, temperature=0.0, max_tokens=32768, timeout_s=300, retries=4):
        if not api_key:
            raise ValueError("missing API key")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout_s = timeout_s
        self.retries = retries

    @classmethod
    def from_provider(cls, provider, model, base_url=None, key_env=None, **kwargs):
        spec = PROVIDERS.get(provider, {})
        base_url = base_url or spec.get("base_url")
        key_env = key_env or spec.get("key_env")
        if not base_url or not key_env:
            raise ValueError(f"unknown provider {provider!r}; pass --base-url and --key-env")
        return cls(base_url, os.environ.get(key_env), model, **kwargs)

    def complete(self, messages) -> dict:
        # Streaming keeps long reasoning requests from sitting on an idle
        # connection, which some servers and networks cut after a few minutes.
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
            "stream_options": {"include_usage": True},
        }).encode()
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
                     "Accept": "text/event-stream"},
        )
        delay = 2.0
        for attempt in range(self.retries + 1):
            start = time.monotonic()
            try:
                with urllib.request.urlopen(request, timeout=self.timeout_s) as resp:
                    result = read_stream(resp)
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read().decode("utf-8", "replace")[:300]
                if exc.code not in RETRY_STATUS or attempt == self.retries:
                    raise RuntimeError(f"HTTP {exc.code}: {detail}") from None
            except (http.client.HTTPException, OSError) as exc:
                # URLError, timeouts, resets and truncated responses (IncompleteRead) are all retried.
                if attempt == self.retries:
                    raise RuntimeError(f"network error: {exc!r}") from None
            time.sleep(delay)
            delay *= 2
        usage = result["usage"] or {}
        return {
            "text": result["text"],
            "finish_reason": result["finish_reason"],
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "latency_s": round(time.monotonic() - start, 2),
            "model_reported": result["model"],
        }
