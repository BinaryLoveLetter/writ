# Phase 8 Web Productization Plan

## Goal

Make the Web/API product the primary daily workflow for full-process automated web-novel writing. CLI scripts remain support tools for checks and release automation, but new user-facing capability should land in Web first.

## 1. Web Workspace Consolidation

- [x] Add a Web-first workspace surface that summarizes recent novels, generation tasks, publish readiness, and next actions.
- [x] Keep existing routes intact while reducing the need to jump between dashboard, detail page, editor, and task center.
- [x] Expose direct actions for continue writing, full-book generation, publish review, export, task recovery, and calibration.
- [x] Cover the workspace with frontend tests.

## 2. Long-Task Reliability

- [x] Add task heartbeat/staleness metadata to task snapshots.
- [x] Distinguish running, paused, completed, failed, cancelled, and stale states in API output.
- [x] Surface latest checkpoint and recovery guidance in the Web task center.
- [x] Add backend and frontend tests for stale/recovery metadata.

## 3. Chapter-Level Human Intervention

- [x] Add a chapter intervention API that summarizes each chapter's edit state, quality checks, and available manual actions.
- [x] Add Web controls for rewrite/continue/checklist/anti-slop/rule-audit entry points without forcing the user into CLI.
- [x] Ensure intervention records do not store provider keys or hidden prompts.
- [x] Add API and component tests for chapter action summaries.

## 4. LLM Cost And Quality Control

- [x] Add a Web-facing LLM control report with model routing, call counters, risk flags, and estimated generation budget.
- [x] Keep real provider calls opt-in and clearly marked.
- [x] Add configurable budget hints without recording secret values.
- [x] Add backend and frontend coverage for the report.

## 5. Production Deployment Preparation

- [x] Add deployment readiness documentation focused on the Web/API product.
- [x] Provide a non-secret environment template and deployment runbook.
- [x] Extend preflight coverage where useful without printing secrets.
- [x] Keep local development defaults working.

## 6. Writing Product Experience

- [ ] Improve story planning and review flow around outline, characters, foreshadowing, rhythm, and publish readiness.
- [ ] Add a compact "next best action" panel so the user can decide what to do after generation or review.
- [ ] Prefer offline deterministic checks for routine use, with live LLM checks as explicit actions.
- [ ] Verify the primary Web flow manually with screenshots.

## Execution Rules

- Stay on the current branch.
- Commit each coherent completed slice.
- Update `DEV_PROGRESS.md` after every finished work segment.
- Do not commit `.env.local`, `.tmp`, generated exports, live reports, or any API key characters.
