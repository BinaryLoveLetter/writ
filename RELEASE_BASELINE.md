# Release Baseline Snapshot

Date: 2026-05-11

This file is the current release baseline for the Web/API product. It records
safe verification metadata only. Do not add API keys, bearer tokens, cookies,
private URLs with embedded secrets, manuscript text, generated live reports, or
local database contents here.

## Product Status

- Primary product surface: Web/API.
- Legacy CLI status: maintenance only; do not expand it unless compatibility
  requires it.
- Current phase: Phase 13 longform quality calibration and operations.
- Completed Phase 12 milestones: M98 task monitoring, M99 task event
  pagination, M100 live MiniMax checkpoint drill, M101 offline failure recovery
  drill, M102 production recovery preflight, M103 release baseline closure.
- Completed Phase 13 milestones: M104 controlled 10-chapter MiniMax trial and
  metadata-only failure-report hardening.
- Public remote exposure status: not ready until manual production environment
  settings in `MANUAL_ACTIONS.md` are completed.

## Routine Verification Baseline

These checks are offline unless explicitly marked as live. Routine release
checks must not call real LLM providers.

| Area | Command | Expected result |
| --- | --- | --- |
| Backend regression | `python -m pytest -q --basetemp=.tmp\pytest_release -p no:cacheprovider` | 170 passed |
| Frontend unit tests | `npm test -- --run` from `web/frontend` | 12 files / 63 tests passed |
| Frontend production build | `npm run build` from `web/frontend` | Vite build and PWA generation pass |
| Browser E2E | `npm run e2e:browser` from `web/frontend` | Passes and writes `.tmp\browser-e2e-next-actions.png` |
| Offline recovery drill | `python scripts\failure_recovery_drill.py --output .tmp\failure_recovery_drill_report.json` | `llm_calls=false`, `content_included=false` |
| Local smoke check | `python scripts\smoke_check.py --port <port> --wait-seconds 90` | `/health`, `/api`, and built frontend pass |
| Production preflight | `python scripts\production_preflight.py --port <port>` with production-like environment variables | Passes with no blockers |
| Secret scan | Project workflow provider-key regex against tracked diffs | No matches |

## Live Provider Baseline

Live checks are optional and quota-consuming. Run them only when explicitly
intended.

- M100 small live MiniMax drill passed: 2 chapters, one cancel/resume cycle,
  JSON/TXT/Markdown exports, publish readiness score 92, metadata-only report.
- Earlier medium live trial passed: 8 chapters, two cancel/resume cycles,
  JSON/TXT/Markdown exports, metadata-only report.
- M104 controlled 10-chapter MiniMax trial exposed a long-output timeout at
  chapter 3 after one successful checkpoint resume and 2 saved chapters. This is
  tracked in `PHASE13_LONGFORM_QUALITY_PLAN.md`; it is not a release blocker for
  the existing small/medium baselines, but it is a blocker for claiming robust
  unattended longform generation.
- Live reports under `.tmp` remain local runtime artifacts and must not be
  committed.

## Release Gates

Before remote exposure:

1. Complete the manual production settings in `MANUAL_ACTIONS.md`.
2. Run the required checks in `PRODUCTION_CHECKLIST.md`.
3. Confirm `scripts\production_config_check.py --strict` has no blockers or
   warnings in the target environment.
4. Confirm a publish candidate passes `scripts\publish_readiness_check.py` and
   any required manual calibration review.
5. Keep `.env.local`, `.tmp`, `data`, logs, local databases, generated exports,
   screenshots, and live reports out of git.

## Known Remaining Non-Blockers

- `python main.py revise title` remains a legacy CLI maintenance item. It does
  not block the Web/API full-flow writing path.
- Production credentials, CORS origin, persistent database volume, and provider
  quota validation are operator tasks and cannot be completed inside the repo.
- Robust unattended 10+ chapter live generation still needs timeout/retry
  hardening before it should be treated as a production promise.
