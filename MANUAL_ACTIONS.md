# Manual Actions

These items require the project owner or deployment operator. Do not record
real API keys, bearer tokens, passwords, cookies, or private secret values in
this file.

## Before Production Exposure

- [ ] Set `AUTH_TOKEN` in the production process environment.
  - Why: the backend currently runs in local development mode without API authentication when this is missing.
  - Where: deployment environment variables, process manager, container secret, or hosting dashboard.
  - Secret handling: store only outside git; never write the token into committed files.
  - Verify: `scripts\production_config_check.py` no longer reports `auth.auth_token` as a blocker.

- [ ] Set `ADMIN_TOKEN` separately from `AUTH_TOKEN`.
  - Why: database and API configuration endpoints should have a separate admin credential.
  - Where: deployment environment variables, process manager, container secret, or hosting dashboard.
  - Secret handling: store only outside git; never write the token into committed files.
  - Verify: `scripts\production_config_check.py` reports `auth.admin_token` as pass.

- [ ] Set `ALLOWED_ORIGINS` to the deployed frontend origin.
  - Why: localhost defaults are acceptable for development but not enough for a remote deployment.
  - Where: production environment variables.
  - Example shape: `https://your-domain.example`.
  - Verify: `scripts\production_config_check.py` no longer reports CORS warnings.

- [ ] Set `DB_DIR` to a persistent backed-up volume.
  - Why: production SQLite data should not live inside the repository working tree.
  - Where: deployment environment variables and filesystem/volume configuration.
  - Recommended shape: an absolute path outside the git checkout, such as a mounted volume or managed persistent disk.
  - Verify: `scripts\production_config_check.py` reports the database directory as writable.

- [ ] Run the production preflight before any remote exposure.
  - Why: it groups blockers, warnings, and info for auth, CORS, DB_DIR, LLM provider config, ignored private paths, frontend build output, release scripts, and offline failure recovery coverage.
  - Where: project root on the target machine or deployment artifact.
  - Verify: `scripts\production_preflight.py --port <port>` exits successfully in the target environment, or run `scripts\production_config_check.py --strict` plus the checklist commands one by one.

## Provider And Content Operations

- [ ] Confirm MiniMax account quota, billing status, and API key validity.
  - Why: real generation, live drills, and long-form writing consume provider quota.
  - Where: MiniMax provider dashboard.
  - Secret handling: keep the key in `.env.local` for local development or deployment secrets for production; never commit it.
  - Verify: run `scripts\llm_connection_check.py --live --max-tokens 16 --timeout 45` when a tiny paid live call is acceptable.

- [ ] Restore true semantic reference search in the Python environment.
  - Why: the local vector index exists, but embedding model loading currently fails with a `PreTrainedModel` import error and semantic search degrades to keyword fallback.
  - Current diagnosis: `sentence-transformers` and `transformers` are installed; `FlagEmbedding` and `torchvision` are missing.
  - Options: install a `torchvision` build compatible with the current `torch` build, or install `FlagEmbedding` to use the preferred BGE-M3 backend.
  - Secret handling: no API key is required for this dependency repair; do not commit downloaded model caches, vector index files, or environment-specific package artifacts.
  - Verify: call `/api/references/vector-index-stats?check_model=true` and confirm `semantic_search_ready=true`, then run a semantic reference search.

- [ ] Run a small live failed-chapter retry sample only when it is useful.
  - Why: M107 already covers the failed-chapter retry state synthetically; M110 live reports now mark whether a real retry sample is recommended.
  - Trigger: run it when a new live MiniMax drill reports concrete `failed_chapter_numbers`, or during final release hardening when provider quota and time budget are acceptable.
  - Secret handling: keep MiniMax credentials in `.env.local` or deployment secrets only; never commit keys, live reports, backend logs, local databases, manuscript exports, or provider payloads.
  - Verify: run `scripts\live_minimax_e2e_check.py` with a small profile and metadata-only `--report-output` under `.tmp`, then inspect `live_retry_decision` and `report_sections.manual_intervention`.

- [ ] Calibrate publish-readiness thresholds with a complete real manuscript.
  - Why: the current gate is deterministic and useful, but final thresholds should be checked against a full target-quality sample.
  - Where: local database containing a complete generated manuscript.
  - How: open the novel's Web detail page, review the manuscript manually, then use the publish-readiness panel's calibration form to save `manual_verdict`, issue tags, reviewer, and notes.
  - Safety: do not paste manuscript excerpts, API keys, provider tokens, or private account data into calibration notes.
  - Verify: run `scripts\publish_readiness_check.py --novel-id <novel_id>` and compare the result with manual review notes; export the metadata-only report with `scripts\publish_calibration_report.py --novel-id <novel_id>`.

## Product Direction

- [x] Use Web/API as the primary product surface.
  - Decision: new writing workflow features should be implemented in `web/` first.
  - CLI scope: keep `main.py` as legacy/maintenance mode; do not expand it unless a compatibility need is explicit.
  - Keep maintaining: `scripts/` automation and release tools, including production preflight, publish-readiness checks, smoke checks, and live MiniMax drills.

## Optional Follow-Up

- [ ] Decide whether to remove or fully implement the legacy CLI title revision command.
  - Why: `python main.py revise title` still prints that title revision is not implemented.
  - Impact: this does not block the Web full-flow writing path.
  - Follow-up if kept: wire the CLI command to title generation logic and add a CLI regression test.
