"""Single entry point for all LLM calls (provider-agnostic via LiteLLM)."""
import json
import re
import time
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Callable

import os

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

ROOT = Path(__file__).resolve().parent.parent
_USAGE_LOCK = Lock()
load_dotenv(ROOT / ".env")
# provider google: the key is GOOGLE_API_KEY in .env; LiteLLM's gemini/ route reads it under another name
if os.getenv("GOOGLE_API_KEY"):
    os.environ.setdefault("GEMINI_API_KEY", os.environ["GOOGLE_API_KEY"])


@lru_cache
def load_config() -> dict:
    # CHIRON_CONFIG=config_sonnet_ref.yaml picks another config file (relative to code/)
    with open(ROOT / os.getenv("CHIRON_CONFIG", "config.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    # env overrides, e.g. LLM_PROVIDER=mock python run.py ...
    cfg["provider"] = os.getenv("LLM_PROVIDER", cfg["provider"])
    cfg["mode"] = os.getenv("PIPELINE_MODE", cfg["mode"])
    cfg["jury"] = os.getenv("JURY", str(cfg.get("jury", "off")))
    return cfg


def model_for(agent: str) -> str:
    cfg = load_config()
    tier = cfg["agents"][agent]
    return cfg["models"][cfg["provider"]][tier]


def _schema_instruction(schema: type[BaseModel]) -> str:
    return (
        "\n\nRespond with a single JSON object only (no prose, no markdown fences) "
        "that validates against this JSON Schema:\n"
        + json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )


def _extract_json(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        return m.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _completion(model: str, messages: list[dict], cfg: dict, max_tokens: int | None = None):
    """litellm.completion with a per-request timeout and retries on transient errors."""
    import litellm  # lazy: slow import

    litellm.drop_params = True  # e.g. Claude 5.5 rejects temperature != 1
    transient = (
        litellm.RateLimitError,  # 429
        litellm.ServiceUnavailableError,  # 503
        litellm.InternalServerError,  # 500
        litellm.Timeout,
        litellm.APIConnectionError,
    )
    retries = cfg.get("num_retries", 3)
    for attempt in range(retries + 1):
        try:
            return litellm.completion(
                model=model,
                messages=messages,
                temperature=cfg.get("temperature", 0),
                timeout=cfg.get("timeout", 120),
                **({"max_tokens": max_tokens} if max_tokens else {}),
            )
        except transient as e:
            if attempt == retries:
                raise
            wait = 5 * 3**attempt
            print(f"[llm] {model}: {type(e).__name__}, retry {attempt + 1}/{retries} in {wait}s")
            time.sleep(wait)


def _log_usage(agent: str, model: str, resp, seconds: float | None = None) -> None:
    """Append token usage of one call to usage.jsonl (see scripts/usage.py for totals)."""
    u = getattr(resp, "usage", None)
    if u is None:
        return
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "agent": agent, "model": model,
           "input_tokens": getattr(u, "prompt_tokens", 0), "output_tokens": getattr(u, "completion_tokens", 0)}
    if seconds is not None:
        rec["seconds"] = round(seconds, 1)
    with _USAGE_LOCK, open(ROOT / "usage.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


# ---------------------------------------------------------------- mock provider
FIXTURES = ROOT / "fixtures"


def _tag(user: str, tag: str) -> str:
    m = re.search(rf"<{tag}\b[^>]*>\n?(.*?)\n?</{tag}>", user, re.S)
    return m.group(1) if m else ""


def _mock_reply(agent: str, user: str, schema: type[BaseModel]) -> str:
    """Fixture fixtures/<agent>.<Schema>.json or fixtures/<agent>.json, with placeholders
    filled from the user message so code checks (verbatim quotes) pass:
      {{all:TAG}}  whole text inside <TAG>...</TAG>
      {{q:TAG}}    first non-empty line inside <TAG>, cut to 60 chars (a verbatim substring)
      {{key:TAG}}  value of key="..." on the first <TAG key="..."> element
    """
    for name in (f"{agent}.{schema.__name__}.json", f"{agent}.json"):
        if (FIXTURES / name).exists():
            text = (FIXTURES / name).read_text(encoding="utf-8")
            break
    else:
        raise FileNotFoundError(f"no mock fixture for agent={agent} schema={schema.__name__}")

    def fill(m: re.Match) -> str:
        kind, tag = m.group(1), m.group(2)
        if kind == "all":
            val = _tag(user, tag)
        elif kind == "q":
            lines = [l.strip() for l in _tag(user, tag).splitlines() if l.strip()]
            val = lines[0][:60].strip() if lines else ""
        else:  # key
            k = re.search(rf'<{tag}\b[^>]*key="([^"]+)"', user)
            val = k.group(1) if k else ""
        return json.dumps(val, ensure_ascii=False)[1:-1]  # JSON-escaped, no outer quotes

    return re.sub(r"\{\{(all|q|key):(\w+)\}\}", fill, text)


def call_llm(
    agent: str,
    system: str,
    user: str,
    schema: type[BaseModel],
    check: Callable[[BaseModel], str | None] | None = None,
) -> BaseModel:
    """Call the model configured for `agent`, return a validated `schema` instance.

    Transient API errors (429/5xx/timeout) are retried with backoff (see _completion).
    On invalid JSON / schema mismatch, or when `check(result)` returns an error text
    (code checks such as "quote is not verbatim"), retries once with that text appended.
    provider: mock -> answers from fixtures/ (no API call).
    """
    cfg = load_config()
    messages = [
        {"role": "system", "content": system + _schema_instruction(schema)},
        {"role": "user", "content": user},
    ]
    last_err = None
    for _ in range(2):
        if cfg["provider"] == "mock":
            raw = _mock_reply(agent, user, schema)
        else:
            t0 = time.monotonic()
            resp = _completion(model_for(agent), messages, cfg, (cfg.get("max_tokens") or {}).get(agent))
            _log_usage(agent, model_for(agent), resp, time.monotonic() - t0)
            raw = resp.choices[0].message.content or ""
        try:
            obj = schema.model_validate_json(_extract_json(raw))
            err = check(obj) if check else None
            if err is None:
                return obj
            last_err = err
        except ValidationError as e:
            last_err = e
        messages += [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": f"Your output was invalid:\n{last_err}\nReturn only corrected JSON."},
        ]
    raise ValueError(f"[{agent}] invalid output after retry: {last_err}")
