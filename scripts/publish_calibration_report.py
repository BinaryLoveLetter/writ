"""Export manual publish-readiness calibration records.

The report contains metadata only: novel id/title, readiness score, manual
verdict, tags, notes, and sanitized readiness summaries. It never exports
chapter/manuscript text or provider secrets.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from web.api.services.publish_calibration import (  # noqa: E402
    build_calibration_report,
    format_calibration_report,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export publish-readiness calibration records without manuscript content.",
    )
    parser.add_argument("--novel-id", help="Limit the report to one novel.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    parser.add_argument("--output", help="Optional file path to write the report.")
    args = parser.parse_args(argv)

    report = build_calibration_report(args.novel_id)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.json else format_calibration_report(report)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
