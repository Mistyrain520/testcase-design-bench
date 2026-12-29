"""Small dependency-free client for OpenAI-compatible chat completions."""

from __future__ import annotations

import json
import os
import time
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .models import JudgeInfrastructureError


class JudgeClient(Protocol):
    def complete(self, system_prompt: str, user_prompt: str) -> str: ...


class OpenAICompatibleJudge:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_sec: float = 120.0,
        max_retries: int = 2,
    ) -> None:
        if not api_key or not base_url or not model:
            raise ValueError("api_key, base_url and model are required")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_sec = timeout_sec
        self._max_retries = max_retries

    @classmethod
    def from_env(cls) -> OpenAICompatibleJudge:
        return cls(
            api_key=os.environ.get("HARBOR_JUDGE_API_KEY", ""),
            base_url=os.environ.get("HARBOR_JUDGE_BASE_URL", ""),
            model=os.environ.get("HARBOR_JUDGE_MODEL", ""),
        )

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self._model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        request = Request(
            f"{self._base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        last_error: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                with urlopen(request, timeout=self._timeout_sec) as response:
                    body = json.loads(response.read().decode("utf-8"))
                content = body["choices"][0]["message"]["content"]
                if not isinstance(content, str):
                    raise JudgeInfrastructureError(
                        "Judge response content is not a string"
                    )
                return content
            except HTTPError as exc:
                last_error = exc
                if exc.code not in {429, 500, 502, 503, 504}:
                    raise JudgeInfrastructureError(
                        f"Judge HTTP error {exc.code}"
                    ) from exc
            except (URLError, TimeoutError, OSError) as exc:
                last_error = exc
            except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
                raise JudgeInfrastructureError(
                    "Judge returned an invalid OpenAI-compatible response"
                ) from exc
            if attempt < self._max_retries:
                time.sleep(2**attempt)
        raise JudgeInfrastructureError(
            f"Judge request failed after {self._max_retries + 1} attempts"
        ) from last_error
