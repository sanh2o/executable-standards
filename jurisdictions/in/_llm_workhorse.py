"""Research, education, and cross-code comparison tool. Not for engineering design. Always verify against the current official published standard.

Cached, budget-capped OpenRouter DeepSeek workhorse client for the India (IN) CPHEEO 2024 pack.

  - Default model: deepseek/deepseek-v4.1-flash
  - Credential lookup: OPENROUTER_API_KEY env var, then ~/.config/openrouter.env
  - Offline by default: requires live=True on cache miss
  - SHA-256 request caching in main/logs/in_llm_cache/<sha256>.json (gitignored)
  - Monthly USD 10.00 cap enforced against main/logs/in_spend.csv under fcntl.flock
"""

from __future__ import annotations

import csv
import fcntl
import hashlib
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Optional

DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MONTHLY_CAP_USD = Decimal("10.00")
MAX_INPUT_BYTES = 24_000
DEFAULT_ENV_FILE = Path.home() / ".config" / "openrouter.env"
MAIN_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = MAIN_DIR / "logs" / "in_llm_cache"
DEFAULT_SPEND_CSV = MAIN_DIR / "logs" / "in_spend.csv"
SPEND_HEADER = [
    "timestamp",
    "model",
    "task",
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "cache_hit",
    "notes",
]


class LLMBudgetOrPolicyError(RuntimeError):
    """Raised on offline cache miss, missing key, budget cap, or API rejection."""


def load_openrouter_key(env_file: Path = DEFAULT_ENV_FILE) -> str:
    """Load OPENROUTER_API_KEY from env or ~/.config/openrouter.env without logging it."""
    val = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if val:
        return val
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "OPENROUTER_API_KEY":
                cleaned = v.strip().strip('"').strip("'")
                if cleaned:
                    return cleaned
    raise LLMBudgetOrPolicyError("OPENROUTER_API_KEY not found in environment or ~/.config/openrouter.env")


def has_openrouter_key(env_file: Path = DEFAULT_ENV_FILE) -> bool:
    """Return True if an OpenRouter key is configured without returning its value."""
    try:
        return bool(load_openrouter_key(env_file))
    except LLMBudgetOrPolicyError:
        return False


def build_request_body(
    messages: list[dict[str, str]],
    model: str = DEFAULT_MODEL,
    temperature: float = 0.0,
    max_tokens: int = 512,
    json_object: bool = True,
    reasoning: Optional[bool] = None,
) -> dict[str, Any]:
    """Construct a canonical OpenRouter payload with data_collection=deny."""
    body: dict[str, Any] = {
        "model": model,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "provider": {"data_collection": "deny"},
        "messages": messages,
    }
    if json_object:
        body["response_format"] = {"type": "json_object"}
    if reasoning is not None:
        body["reasoning"] = {"enabled": reasoning}
    return body


def request_digest(body: dict[str, Any]) -> str:
    """Return canonical SHA-256 hex digest for a request payload."""
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _ensure_spend_csv(spend_csv: Path) -> None:
    spend_csv.parent.mkdir(parents=True, exist_ok=True)
    if not spend_csv.is_file() or spend_csv.stat().st_size == 0:
        with spend_csv.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(SPEND_HEADER)


def _month_spend_usd(spend_csv: Path, month_prefix: str) -> Decimal:
    total = Decimal("0")
    if not spend_csv.is_file():
        return total
    with spend_csv.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            ts = (row.get("timestamp") or "").strip()
            if ts.startswith(month_prefix):
                raw_cost = (row.get("cost_usd") or "0").strip()
                if raw_cost:
                    total += Decimal(raw_cost)
    return total


def _append_spend(
    spend_csv: Path,
    model: str,
    task: str,
    in_tok: int,
    out_tok: int,
    cost_usd: Decimal,
    cache_hit: bool,
    notes: str,
) -> None:
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with spend_csv.open("a", encoding="utf-8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(
            [
                now_iso,
                model,
                task,
                in_tok,
                out_tok,
                f"{cost_usd:.6f}",
                str(cache_hit).lower(),
                notes,
            ]
        )


def call_openrouter(
    messages: list[dict[str, str]],
    task: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.0,
    max_tokens: int = 512,
    json_object: bool = True,
    live: bool = False,
    cache_dir: Path = DEFAULT_CACHE_DIR,
    spend_csv: Path = DEFAULT_SPEND_CSV,
    env_file: Path = DEFAULT_ENV_FILE,
    monthly_cap_usd: Decimal = DEFAULT_MONTHLY_CAP_USD,
    timeout_sec: int = 45,
    reasoning: Optional[bool] = None,
) -> dict[str, Any]:
    """Return cached or live OpenRouter response while enforcing SHA-256 caching and monthly cap."""
    body = build_request_body(
        messages=messages,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        json_object=json_object,
        reasoning=reasoning,
    )
    payload_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if len(payload_bytes) > MAX_INPUT_BYTES:
        raise LLMBudgetOrPolicyError(
            f"Payload size {len(payload_bytes)} exceeds MAX_INPUT_BYTES={MAX_INPUT_BYTES}"
        )

    digest = request_digest(body)
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{digest}.json"

    if cache_file.is_file():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        cached["cache_hit"] = True
        cached["sha256"] = digest
        return cached

    if not live:
        raise LLMBudgetOrPolicyError(
            f"Offline cache miss for {digest[:12]}; pass live=True to permit OpenRouter call"
        )

    api_key = load_openrouter_key(env_file)
    _ensure_spend_csv(spend_csv)
    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")

    lock_file = spend_csv.with_suffix(".lock")
    with lock_file.open("a+", encoding="utf-8") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            spent = _month_spend_usd(spend_csv, month_prefix)
            if spent >= monthly_cap_usd:
                raise LLMBudgetOrPolicyError(
                    f"Monthly OpenRouter spend ${spent:.4f} reached cap ${monthly_cap_usd:.2f}"
                )

            req = urllib.request.Request(
                OPENROUTER_URL,
                data=payload_bytes,
                method="POST",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/sanh2o/executable-standards",
                    "X-Title": "ExecutableStandards India CPHEEO Pack",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                    raw_resp = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                msg = exc.read().decode("utf-8", errors="replace")[:300]
                raise LLMBudgetOrPolicyError(f"OpenRouter HTTP {exc.code}: {msg}") from exc
            except urllib.error.URLError as exc:
                raise LLMBudgetOrPolicyError(f"OpenRouter network error: {exc}") from exc

            usage = raw_resp.get("usage") or {}
            in_tok = int(usage.get("prompt_tokens") or 0)
            out_tok = int(usage.get("completion_tokens") or 0)
            cost_raw = usage.get("cost")
            if cost_raw is None:
                cost = (Decimal(in_tok) * Decimal("0.05") + Decimal(out_tok) * Decimal("0.48")) / Decimal("1000000")
            else:
                cost = Decimal(str(cost_raw))

            choices = raw_resp.get("choices") or []
            content = ((choices[0].get("message") or {}).get("content") or "") if choices else ""
            result = {
                "sha256": digest,
                "model": raw_resp.get("model") or model,
                "task": task,
                "content": content,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "cost_usd": float(cost),
                "cache_hit": False,
            }
            if content.strip():
                cache_file.write_text(json.dumps(result, indent=2), encoding="utf-8")
            _append_spend(spend_csv, result["model"], task, in_tok, out_tok, cost, False, f"sha256:{digest[:12]}")
            return result
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def workhorse_status(
    main_dir: Path = MAIN_DIR,
    env_file: Path = DEFAULT_ENV_FILE,
    monthly_cap_usd: Decimal = DEFAULT_MONTHLY_CAP_USD,
) -> dict[str, Any]:
    """Return safe, secret-free telemetry for the OpenRouter DeepSeek workhorse."""
    spend_csv = main_dir / "logs" / "in_spend.csv"
    cache_dir = main_dir / "logs" / "in_llm_cache"
    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")
    recent_runs: list[dict[str, Any]] = []
    total_tokens = 0
    if spend_csv.is_file():
        with spend_csv.open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            total_tokens += int(r.get("input_tokens") or 0) + int(r.get("output_tokens") or 0)
        recent_runs = rows[-10:][::-1]
    cache_entries = len(list(cache_dir.glob("*.json"))) if cache_dir.is_dir() else 0
    spent = _month_spend_usd(spend_csv, month_prefix)
    return {
        "model": DEFAULT_MODEL,
        "provider_policy": "data_collection: deny",
        "offline_default": True,
        "key_configured": has_openrouter_key(env_file),
        "env_file_present": env_file.is_file(),
        "cache_entries": cache_entries,
        "monthly_spent_usd": float(spent),
        "monthly_cap_usd": float(monthly_cap_usd),
        "total_tokens": total_tokens,
        "recent_runs": recent_runs,
    }
