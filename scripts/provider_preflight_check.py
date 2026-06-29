"""本地 provider/API 可用性预检命令。

用途：真实生成前先执行一次最小 LLM 请求，提前识别鉴权、额度、模型、
限流、超时或网络问题。输出只包含脱敏后的元信息，不记录 API Key。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="真实生成前执行一次最小 provider/API 可用性预检。",
    )
    parser.add_argument(
        "--task-type",
        default="generation",
        help="LLMRouter task_type，默认 generation。",
    )
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=20.0,
        help="单次预检超时时间，默认 20 秒。",
    )
    parser.add_argument(
        "--json-output",
        default="",
        help="可选：把脱敏后的预检结果写入指定 JSON 文件。",
    )
    parser.add_argument(
        "--allow-failure",
        action="store_true",
        help="即使预检失败也返回退出码 0，适合只采集报告的流程。",
    )
    return parser


async def _run(args: argparse.Namespace) -> int:
    from web.api.services.provider_preflight import run_provider_preflight

    result = await run_provider_preflight(
        task_type=args.task_type,
        timeout_seconds=args.timeout_seconds,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print(payload)

    if args.json_output:
        output_path = Path(args.json_output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(payload + "\n", encoding="utf-8")

    if result.get("success") or args.allow_failure:
        return 0
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout_seconds < 3 or args.timeout_seconds > 120:
        parser.error("--timeout-seconds 必须在 3 到 120 秒之间")
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
