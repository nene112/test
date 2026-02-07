from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMConfig:
    api_base: str
    api_key: str
    model: str


@dataclass
class ExtractionResult:
    research_question: Optional[str]
    methods: Optional[str]
    results: Optional[str]
    conclusion: Optional[str]


def _build_payload(model: str, content: str) -> dict:
    return {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a research assistant. Extract the following fields "
                    "from the paper abstract/content. Return JSON with keys: "
                    "research_question, methods, results, conclusion."
                ),
            },
            {"role": "user", "content": content},
        ],
        "temperature": 0.2,
    }


def extract_structured(config: LLMConfig, content: str) -> ExtractionResult:
    if not content:
        return ExtractionResult(None, None, None, None)

    payload = json.dumps(_build_payload(config.model, content)).encode("utf-8")
    request = urllib.request.Request(
        f"{config.api_base.rstrip('/')}/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read().decode("utf-8")

    data = json.loads(raw)
    message = data["choices"][0]["message"]["content"]
    try:
        extracted = json.loads(message)
    except json.JSONDecodeError:
        extracted = {}

    return ExtractionResult(
        research_question=extracted.get("research_question"),
        methods=extracted.get("methods"),
        results=extracted.get("results"),
        conclusion=extracted.get("conclusion"),
    )
