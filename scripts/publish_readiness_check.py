"""Run the offline publish-readiness gate for a novel."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from web.api.services.publish_readiness import (  # noqa: E402
    ReadinessOptions,
    describe_readiness_thresholds,
    evaluate_novel_publish_readiness,
    format_readiness_report,
    format_threshold_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run deterministic publish-readiness checks without LLM calls.",
    )
    parser.add_argument("--novel-id", help="Novel id to evaluate.")
    parser.add_argument("--min-progress", type=float, default=100.0)
    parser.add_argument("--min-overall-health", type=float, default=70.0)
    parser.add_argument("--min-chapter-word-ratio", type=float, default=0.7)
    parser.add_argument("--max-avg-slop-score", type=float, default=8.0)
    parser.add_argument("--max-chapter-slop-score", type=float, default=15.0)
    parser.add_argument("--require-self-checks", action="store_true")
    parser.add_argument(
        "--explain-thresholds",
        action="store_true",
        help="Print the publish gate threshold guide without evaluating a novel.",
    )
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = parser.parse_args(argv)

    options = ReadinessOptions(
        min_progress_pct=args.min_progress,
        min_overall_health=args.min_overall_health,
        min_chapter_word_ratio=args.min_chapter_word_ratio,
        max_avg_slop_score=args.max_avg_slop_score,
        max_chapter_slop_score=args.max_chapter_slop_score,
        require_self_checks=args.require_self_checks,
    )

    if args.explain_thresholds:
        description = describe_readiness_thresholds(options)
        if args.json:
            print(json.dumps(description, ensure_ascii=False, indent=2))
        else:
            print(format_threshold_report(description))
        return 0

    if not args.novel_id:
        parser.error("--novel-id is required unless --explain-thresholds is used.")

    result = evaluate_novel_publish_readiness(args.novel_id, options)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_readiness_report(result))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
