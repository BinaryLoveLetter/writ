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

- Long chapter generation can exceed the current 600 second backend chapter
  timeout with MiniMax-M2.7 at 1500 target words and richer context.
- Reference style retrieval degraded to keyword search in this environment when
  optional semantic dependencies failed to import.
- The failed live task is intentionally left in local ignored data for manual
  inspection; it is not a release artifact.

## Next Recommended Slice

M105 should make long runs more tolerant without hiding quality failures:

1. Add a configurable per-chapter timeout for generation tasks, with a safe
   production default and clear docs.
2. Add a "failed chapter resume/retry" live drill path that can continue after a
   chapter timeout without recreating the whole novel.
3. Capture metadata-only timeout categories in the task center and release
   reports, so operators can distinguish provider latency from content-quality
   blockers.
4. Re-run a controlled 6-10 chapter MiniMax trial after the timeout and retry
   behavior is adjusted.
