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

## M106 Result: MiniMax Timeout Calibration

Date: 2026-05-11

Command shape:

```powershell
python scripts\live_minimax_e2e_check.py --root-url http://127.0.0.1:<port> --profile medium --chapters 6 --chapter-length 1500 --chapter-timeout-seconds 1200 --breakpoint-chapters 1,3 --export-formats json,txt,markdown --report-output .tmp\m106_live_minimax_report.json --keep-data --max-failures 2
```

Observed live result:

- Real MiniMax connectivity passed before the calibration run.
- The controlled run completed 6/6 chapters with 0 failed chapters.
- Breakpoint cancellation and resume passed after chapters 1 and 3
  (`resume_count=2`).
- The run used `chapter_timeout_seconds=1200`; the live drill wait budget is
  now derived from remaining chapters instead of one fixed outer timeout.
- Estimated budget was 9000 target words and 23400 total tokens.
- Export metadata: JSON 6 chapters / 13580 words; TXT 13948 chars; Markdown
  13745 chars.
- Backend publish-readiness API passed with score 92, 0 blockers, and 2
  warnings: low conflict-rate metadata and missing self-check coverage.
- The generated report and backend APIs continued to mark
  `content_included=false`; `.tmp` reports, local database, logs, manuscript
  output, and API key values are not committed.

Script hardening completed in M106:

- `scripts/live_minimax_e2e_check.py` now records `status_poll_count` and safe
  per-chapter completed/failed observations in reports.
- Completion observations preserve the first observed completion time instead
  of being overwritten by later polling.
- The live drill publish-readiness check now calls the active backend API so it
  reads the same `DB_DIR` as the generation task. During this run, the old
  local-readiness path returned a false score of 0 because it was pointed at a
  different database; the backend API result was the reliable score of 92.
- Metadata reports are written as ASCII-safe JSON and status strings are
  redacted through the same safe text path used for errors.

Calibration decision:

- For the current medium longform profile (6 chapters, 1500 target words per
  chapter, MiniMax-M2.7), `chapter_timeout_seconds=1200` is a workable default.
- This does not yet prove full unattended stability for 10+ chapters or richer
  context; it only closes the M104 timeout failure for a controlled 6-chapter
  sample.

## M107 Result: Synthetic Failed-Chapter Retry Drill

Date: 2026-05-11

Completed:

- Extended `scripts/failure_recovery_drill.py` with a synthetic failed-chapter
  retry segment that does not call a real LLM provider.
- The drill creates an isolated checkpoint with chapter 1 completed and chapter
  2 failed, resumes from chapter 2, runs a fake metadata-only chapter engine,
  and verifies chapters 2 and 3 complete.
- The retry result verifies `failed_chapter_numbers=[]`,
  `completed_chapter_numbers=[1, 2, 3]`, `failure_cleared=true`, retry
  completion events for chapters 2 and 3, and checkpoint removal after success.
- The drill report remains metadata-only and records no manuscript text,
  prompts, provider payloads, logs, databases, or API key values.

Verification:

- `python -m py_compile scripts\failure_recovery_drill.py tests\test_failure_recovery_drill.py`
- `pytest -q tests/test_failure_recovery_drill.py tests/test_generation_resume.py --basetemp=.tmp\pytest_m107_final -p no:cacheprovider` = 21 passed
- `python scripts\failure_recovery_drill.py --workspace .tmp\m107_failure_recovery_workspace_final --output .tmp\m107_failure_recovery_report_final.json` passed with `llm_calls=false` and `content_included=false`

## M108 Result: Post-Generation Self-Check Queue Follow-Up

Date: 2026-05-12

Completed:

- Added a post-generation `self_check_queue` follow-up action to the one-click
  pipeline when the completed manuscript still has missing, invalid, or
  low-score chapter self-check records.
- The action targets the existing metadata-only dry-run queue endpoint:
  `/api/chapters/self-check-queue/{novel_id}?action_type=all&limit=20`.
- The pipeline keeps publish-readiness and export actions after the self-check
  queue preview, so the intended order is now: preview/fill self-check coverage,
  run publish readiness, then export.
- The frontend generator follow-up action runner can execute the
  `self_check_queue` preview, records only queue metadata, and does not execute
  LLM calls or return chapter content.

Verification:

- `python -m py_compile web\api\routes\generator.py tests\test_pipeline_persistence.py`
- `pytest -q tests/test_pipeline_persistence.py tests/test_chapter_self_check_plan.py tests/test_publish_readiness.py --basetemp=.tmp\pytest_m108_self_check_final -p no:cacheprovider` = 42 passed
- `npm test -- --run src/tests/generator.test.js` from `web/frontend` = 8 passed
- `npm run build` from `web/frontend` passed

## M109 Result: Semantic Retrieval Dependency Diagnostics

Date: 2026-05-12

Completed:

- Reproduced the semantic retrieval failure: the vector index is present
  (`38120` vectors locally), but runtime embedding model loading fails with
  `ModuleNotFoundError: Could not import module 'PreTrainedModel'`.
- Added safe semantic dependency diagnostics to `vector_search.py`, separating
  index availability from runtime embedding-model availability.
- `/api/references/vector-index-stats` now returns diagnostic metadata and can
  run an explicit model check with `check_model=true`.
- `/api/references/semantic-search` now accepts the frontend POST body shape
  (`query`, `top_k`) and returns keyword fallback results with structured
  metadata when semantic search cannot load the embedding backend.
- The References UI now warns when semantic search degraded to keyword search
  instead of presenting it as a normal semantic result.

Current local diagnosis:

- `FlagEmbedding`: missing.
- `sentence-transformers`: installed.
- `transformers`: installed.
- `torchvision`: missing.
- Recommended operator action: install a `torchvision` build compatible with
  the current `torch` build, or install `FlagEmbedding` and rebuild/recheck the
  vector index.

Verification:

- `python -m py_compile web\api\services\vector_search.py web\api\routes\references.py tests\test_vector_search_diagnostics.py`
- `pytest -q tests/test_vector_search_diagnostics.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m109_vector_diag_final -p no:cacheprovider` = 4 passed
- `npm run build` from `web/frontend` passed
- Runtime diagnostic confirmed `semantic_search_ready=false`,
  `degraded_to_keyword=true`, and the `PreTrainedModel` import failure without
  recording any secrets or reference text.

## M110 Result: Live Retry Decision And Report Separation

Date: 2026-05-12

Completed:

- Upgraded `scripts/live_minimax_e2e_check.py` metadata reports with explicit
  `report_sections` for provider latency, content-quality readiness, semantic
  dependency health, and manual intervention.
- Added `live_retry_decision` so the report states whether a small live
  failed-chapter retry sample is recommended.
- Current decision: do not spend another live MiniMax retry sample by default.
  The synthetic failed-chapter retry drill is already covered by M107, and a
  live retry is most useful only after a new live run exposes concrete
  `failed_chapter_numbers` or during final release hardening.
- Successful live runs now collect semantic reference diagnostics from
  `/api/references/vector-index-stats?check_model=false` and keep the result
  metadata-only.
- Dry-run and failure reports keep `content_included=false`; they do not store
  manuscript text, prompts, provider payloads, logs, databases, or API key
  values.

Verification:

- `python -m py_compile scripts\live_minimax_e2e_check.py tests\test_live_minimax_e2e_check.py`
- `pytest -q tests/test_live_minimax_e2e_check.py --basetemp=.tmp\pytest_m110_live_report -p no:cacheprovider` = 11 passed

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

- Longer runs can still exceed the selected timeout with MiniMax-M2.7 at 1500
  target words and richer context; M106 calibrated the 6-chapter medium case,
  but it does not prove the best value for 10+ chapter unattended runs.
- Reference style retrieval now reports structured diagnostics when optional
  semantic dependencies fail; the current local environment still needs
  `torchvision` compatibility or `FlagEmbedding` for true semantic retrieval.
- The failed live task is intentionally left in local ignored data for manual
  inspection; it is not a release artifact.
- M110 makes live reports easier to triage, but it is not a substitute for a
  final release-length manuscript calibration run.

## M111 Result: Web Operations Summary

Date: 2026-05-12

Completed:

- Added `GET /api/generator/operations-summary`, a metadata-only Web-facing
  operations summary that aggregates task-monitor health, publish-readiness
  status, semantic retrieval health, and manual action categories.
- The Product Workspace now shows the operations summary on the main dashboard:
  task health, publish status, semantic retrieval status, and manual action
  count.
- The summary keeps manuscript text, prompt payloads, provider payloads, event
  payloads, configs, local reports, and credentials out of the response.
- Browser verification on `http://127.0.0.1:8765/` confirmed the workspace
  rendered the real local summary: task warning, publish passed, semantic
  degraded, and two manual action items.

Verification:

- `python -m py_compile web/api/services/task_snapshot.py web/api/routes/generator.py tests/test_task_snapshot.py`
- `pytest -q tests/test_task_snapshot.py tests/test_api_smoke.py --basetemp=.tmp\pytest_m111_ops_summary -p no:cacheprovider` = 8 passed
- `npm test -- --run src/tests/product-workspace.test.js` = 2 passed
- `npm run build` from `web/frontend` passed
- Browser check with the in-app browser passed after dismissing onboarding.

## M113 Result: 语义检索诊断面板 ✅ Completed

Date: 2026-05-12

**Summary**: The semantic retrieval diagnostics panel is now complete in Web. The References page
shows a diagnostics panel that exposes readiness status, keyword fallback indicator, runtime model
check state, vector count, embedding model, dependency status, and safe repair suggestions — all
without leaking local file paths, API keys, or provider payloads.

### What was built
1. **Backend** — sanitized `index_dir` to return only a relative path (`data/vector_index`) via
   `_safe_index_dir()`.
2. **Frontend panel** — `VectorDiagnosticsPanel.vue` now shows:
   - Readiness banner with explicit "关键词降级" badge when degraded
   - Status indicators: 语义检索状态 (可用/降级/未构建/异常), 关键词降级 (是/否), 运行时模型检查 (已通过/未通过/未执行)
   - Degraded reason block (sanitized)
   - Stats grid: vector count, index type, embedding model, model backend, device, safe index path
   - Dependency table
   - Fix suggestions with severity labels and actionable commands
   - "运行诊断" button triggers `check_model=true`
3. **Dashboard → References flow** — `修复语义检索` now routes to `/references?open=diagnostics`
   which auto-opens the diagnostics panel.
4. **Path aliases** — Added `@` → `src/` alias to both `vite.config.js` and `vitest.config.js`
   for consistent imports.
5. **Tests** — 8 frontend tests covering light/heavy checks, degraded/error/fallback states,
   and sensitive data exclusion; 5 backend tests covering safe path, required fields,
   and runtime checks.

### Closed loop
```
运营摘要提示降级 → 点击修复语义检索 → 进入 References → 看到诊断面板 →
运行诊断 → 获得安全可执行的修复建议
```

### Verification
- `npm test -- --run` = 74 passed (13 files)
- `pytest -q tests/test_vector_search_diagnostics.py -k "not slow"` = 5 passed
- `npm run build` passed
- Security scan confirms no API key, password, secret, token, local path, or provider payload

### Follow-up Review Supplement
- Added the missing `GET /api/references/vector-diagnostics` backend route used by
  the Web diagnostics panel.
- The route returns `content_included=false` and sanitizes internal failures to a
  generic 500 detail instead of exposing exception text, local paths, or secret-like
  values.
- Added backend route regression tests for metadata-only success payloads and
  sanitized failure payloads.
- Supplement verification: `python -m py_compile web/api/routes/references.py web/api/services/vector_search.py tests/test_vector_search_diagnostics.py` passed; `pytest -q tests/test_vector_search_diagnostics.py -k "not slow" --basetemp=.tmp\pytest_m113_supplement -p no:cacheprovider` = 7 passed, 1 deselected; `npm test -- --run src/tests/vector-diagnostics-panel.test.js src/tests/product-workspace.test.js` = 12 passed; `npm run build` passed.

### Self-review
No real MiniMax call was made. The diagnostics panel checks local semantic retrieval dependencies
only — no external writing model calls. No API key, provider secret, manuscript text, prompt
payload, provider payload, local report, `.env.local`, `.tmp` log, SQLite database, vector index
file, screenshot, or build artifact is intended for commit.

---

## 🎉 Phase 13 Complete

All planned milestones (M107-M113) have been delivered:
- M107: Synthetic failed-chapter retry drill
- M108: Post-generation self-check queue follow-up
- M109: Semantic retrieval dependency diagnostics
- M110: Live retry decision and report separation
- M111: Web operations summary
- M112: Actionable operations summary
- **M113: 语义检索诊断面板** ← NEW

---

## Next Recommended Slice

Phase 13 is complete. The Web product now has a fully operational quality assurance
and diagnostics suite. Next area to consider: self-healing for common dependency issues
(automatic retry/reinstall guidance for missing embedding dependencies).
