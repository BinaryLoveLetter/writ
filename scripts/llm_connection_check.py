"""Check the configured LLM provider without exposing credentials.

By default this script only validates local configuration. Pass ``--live`` to
send one very small request to the configured model.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import init_config
from llm_client import LLMClient


SECRET_PATTERNS = [
    re.compile(r"s" r"k-[A-Za-z0-9_\-]{12,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{12,}", re.IGNORECASE),
]


def _redact(text: object, api_key: str = "") -> str:
    safe = str(text)
    if api_key:
        safe = safe.replace(api_key, "***")
    for pattern in SECRET_PATTERNS:
        safe = pattern.sub("***", safe)
    return safe


async def _run_live_check(prompt: str, max_tokens: int, timeout: float) -> str:
    client = LLMClient()
    return await client.async_generate_text(
        prompt=prompt,
        system_prompt="You are a connection check. Reply briefly.",
        max_tokens=max_tokens,
        temperature=0.1,
        retry_count=1,
        timeout=timeout,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate configured LLM settings.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Send one small request to the configured LLM provider. This may consume API quota.",
    )
    parser.add_argument("--prompt", default="请只回复：OK", help="Prompt used for --live checks.")
    parser.add_argument("--max-tokens", type=int, default=16)
    parser.add_argument("--timeout", type=float, default=45)
    args = parser.parse_args(argv)

    cfg = init_config()
    client = LLMClient()

    print("LLM configuration:")
    print(f"- provider: {cfg.llm_provider}")
    print(f"- model: {cfg.llm_model}")
    print(f"- litellm_model: {client.model}")
    print(f"- base_url: {cfg.llm_base_url or '(default)'}")
    print(f"- api_key_configured: {bool(cfg.llm_api_key)}")

    if not cfg.llm_api_key:
        print("ERROR: LLM_API_KEY is not configured.", file=sys.stderr)
        return 2

    if not args.live:
        print("Dry run only. Add --live to send one small provider request.")
        return 0

    try:
        response = asyncio.run(_run_live_check(args.prompt, args.max_tokens, args.timeout))
    except Exception as exc:
        print("Live LLM check failed:", file=sys.stderr)
        print(_redact(exc, cfg.llm_api_key), file=sys.stderr)
        return 1

    print("Live LLM check passed.")
    print(f"Response: {_redact(response, cfg.llm_api_key)[:200]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
