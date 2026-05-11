# Phase 13: Longform Quality Calibration And Operations Plan

Goal: move from "the Web/API flow works" to "longer real writing runs are
measurable, recoverable, and ready for quality calibration." This plan records
safe metadata only. Do not add API keys, provider secrets, manuscript text, live
payloads, or `.tmp` reports.

## M104 Result: Controlled MiniMax 10-Chapter Trial

Date: 2026-05-11

Command shape:

```powershell
python scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:<port> --profile medium --chapters 10 --chapter-length 1500 --breakpoint-chapters 1,3,6 --export-formats json,txt,markdown --report-output .tmp\m104_live_minimax_report.json --keep-data --max-failures 2
```

Dry-run budget:

- Chapters: 10
- Target chapter length: 1500
- Breakpoint chapters: 1, 3, 6
- Estimated words: 15000
- Estimated total tokens: 39000
- Expected writing calls: 10
- Expected monitoring calls: 20

Observed live result:

- Real MiniMax connectivity passed before the trial.
- Chapter 1 completed, cancellation was requested, checkpoint was written, and
  resume from chapter 2 succeeded.
- Chapter 2 completed.
- Chapter 3 hit the backend chapter generation timeout.
- Local database snapshot showed 2 saved chapters and 5170 total words.
- Task state remained `running` with `completed_chapters=[1, 2]`,
  `failed_chapters=[3]`, and `progress_percent=20.0` when the runner stopped.
- Task events recorded `chapter_completed` for chapters 1 and 2, plus
  `chapter_failed` for chapter 3.
- No live report, local database, generated manuscript, backend logs, or API key
  values are committed.

## M105 Result: Configurable Chapter Timeout

Date: 2026-05-11

Completed:

- Added `GenerationConfig.chapter_timeout_seconds` with a default of 600
  seconds and a guarded range of 60-3600 seconds.
- `/api/generator/start` and the one-click pipeline now pass the configured
  timeout into background generation tasks.
- Sequential, concurrent, and volume generation paths now use the configured
  timeout instead of the hard-coded 600 second value.
- Task diagnostic events now include `chapter_timeout_seconds` in
  `task_started`, `task_running`, and timeout/empty-result chapter failure
  payloads.
- The Web generator config exposes the timeout field and sends it with start
  requests.
- `scripts/live_minimax_e2e_check.py` accepts `--chapter-timeout-seconds` and
  records the selected value in metadata-only dry-run/live/failure reports.

Verification:

- `python -m py_compile web\api\services\task_manager.py web\api\services\novel_generator.py web\api\routes\generator.py scripts\live_minimax_e2e_check.py tests\test_generation_resume.py tests\test_live_minimax_e2e_check.py`
- `pytest -q tests/test_generation_resume.py tests/test_live_minimax_e2e_check.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m105_relevant -p no:cacheprovider` = 26 passed
- `pytest -q --basetemp=.tmp\pytest_m105_full -p no:cacheprovider` = 173 passed
- `npm test -- --run` = 63 passed
- `npm run build` passed
- `python scripts\live_minimax_e2e_check.py --dry-run --profile medium --chapters 10 --chapter-length 1500 --chapter-timeout-seconds 1200 --breakpoint-chapters 1,3,6 --export-formats json,txt,markdown --report-output .tmp\m105_live_minimax_dry_report.json` passed with `llm_calls=false` and `content_included=false`

## Engineering Follow-Up From M104

Completed in M104:

- `scripts/live_minimax_e2e_check.py` now writes a metadata-only failure report
  when a live run fails or times out.
- Failure reports include safe fields such as profile, chapter count, token
  estimate, resume count, last task status, failed chapter numbers, and error
  type/message.
- Failure reports explicitly keep `content_included=false` and redact key-like
  strings from error text.
- Breakpoint waiting now stops early when the target chapter fails, instead of
  waiting until the outer drill timeout.

Remaining technical risks:

- Long chapter generation can still exceed the selected timeout with
  MiniMax-M2.7 at 1500 target words and richer context; M105 makes this
  configurable and visible, but it does not prove the best production value.
- Reference style retrieval degraded to keyword search in this environment when
  optional semantic dependencies failed to import.
- The failed live task is intentionally left in local ignored data for manual
  inspection; it is not a release artifact.

## Next Recommended Slice

M106 should calibrate the new timeout setting with a controlled live run:

1. Re-run a controlled 6-10 chapter MiniMax trial with
   `--chapter-timeout-seconds 1200` or `1800`, keeping reports metadata-only.
2. Decide the recommended longform timeout profile from observed chapter
   latency rather than guessing.
3. Add an explicit failed-chapter retry drill if the next live run still leaves
   isolated failed chapters after timeout adjustment.
4. Continue separating provider latency, content-quality blockers, and manual
   operator intervention in task reports.
