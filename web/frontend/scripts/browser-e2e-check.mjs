import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "playwright-core";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const FRONTEND_DIR = path.resolve(__dirname, "..");
const ROOT_DIR = path.resolve(FRONTEND_DIR, "..", "..");
const HOST = "127.0.0.1";
const UI_TIMEOUT = 10000;
const NAVIGATION_TIMEOUT = 10000;
const readEnv = (value, fallback = "") => {
  if (typeof value !== "string") {
    return fallback;
  }
  const trimmed = value.trim();
  return trimmed === "" ? fallback : trimmed;
};
const BACKEND_API_URL = readEnv(
  process.env.BROWSER_E2E_API_URL,
  "http://127.0.0.1:8000",
);

const TEST_NOVEL_ID = "browser-e2e-novel";
const TEST_CHAPTER_ID = "browser-e2e-chapter-1";
const GENERATED_CONTENT = "Generated browser E2E chapter content.";
const REVISION_CONTENT = `${GENERATED_CONTENT}\n\nManual revision saved by browser E2E.`;
const ACTION_PANEL_SCREENSHOT = path.join(
  ROOT_DIR,
  ".tmp",
  "browser-e2e-next-actions.png",
);
const SELF_CHECK_PLAN_SCREENSHOT = path.join(
  ROOT_DIR,
  ".tmp",
  "browser-e2e-self-check-plan.png",
);
const TASK_CENTER_SCREENSHOT = path.join(
  ROOT_DIR,
  ".tmp",
  "browser-e2e-task-center.png",
);
const CHARACTERS_SCREENSHOT = path.join(
  ROOT_DIR,
  ".tmp",
  "browser-e2e-characters.png",
);
const CHARACTER_DRAFT_SCREENSHOT = path.join(
  ROOT_DIR,
  ".tmp",
  "browser-e2e-character-issue-draft.png",
);
const envInt = (value, fallback = null) => {
  const parsed = Number((typeof value === "string" ? value.trim() : "").trim());
  if (!Number.isFinite(parsed) || parsed <= 0 || !Number.isInteger(parsed))
    return fallback;
  return parsed;
};

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function sensitiveTextPattern() {
  const keyPrefixes = ["cp", "ant", "proj"]
    .map((kind) => `sk-${kind}-`)
    .join("|");
  return new RegExp(`${keyPrefixes}|Bearer\\s+[A-Za-z0-9._~+/=-]{8,}`, "i");
}

const SENSITIVE_TEXT_PATTERN = sensitiveTextPattern();

function assertNoSensitiveText(text, surface) {
  assert(
    !SENSITIVE_TEXT_PATTERN.test(text),
    `${surface} exposed key-shaped sensitive text`,
  );
}

function assertScreenshotFile(screenshotPath) {
  assert(
    fs.existsSync(screenshotPath) && fs.statSync(screenshotPath).size > 0,
    `missing browser screenshot: ${screenshotPath}`,
  );
}

async function screenshotAndAssert(target, screenshotPath, options = {}) {
  const page = typeof target.page === "function" ? target.page() : target;
  const client = await page.context().newCDPSession(page);
  const result = await client.send("Page.captureScreenshot", {
    format: "png",
    fromSurface: true,
    captureBeyondViewport: Boolean(options.fullPage),
  });
  fs.mkdirSync(path.dirname(screenshotPath), { recursive: true });
  fs.writeFileSync(screenshotPath, Buffer.from(result.data, "base64"));
  await client.detach();
  assertScreenshotFile(screenshotPath);
}

async function gotoAppPage(page, baseUrl, appPath, readySelector) {
  await page.goto(`${baseUrl}${appPath}`, {
    waitUntil: "domcontentloaded",
    timeout: NAVIGATION_TIMEOUT,
  });
  await page
    .locator(readySelector)
    .waitFor({ state: "visible", timeout: UI_TIMEOUT });
}

async function waitForAppLocation(page, expectedLocation) {
  try {
    await page.waitForFunction(
      (location) =>
        `${window.location.pathname}${window.location.search}` === location,
      expectedLocation,
      { timeout: NAVIGATION_TIMEOUT },
    );
  } catch (error) {
    throw new Error(
      `Timed out waiting for app location ${expectedLocation}; current URL is ${page.url()}`,
    );
  }
}

async function expectCount(locator, expected, message) {
  const count = await locator.count();
  assert(count === expected, `${message}: expected ${expected}, got ${count}`);
}

function browserExecutablePath() {
  const candidates = [
    process.env.BROWSER_EXECUTABLE_PATH,
    process.env.PLAYWRIGHT_CHROME_EXECUTABLE_PATH,
    process.platform === "win32" &&
      path.join(
        process.env["ProgramFiles(x86)"] || "",
        "Microsoft",
        "Edge",
        "Application",
        "msedge.exe",
      ),
    process.platform === "win32" &&
      path.join(
        process.env.ProgramFiles || "",
        "Microsoft",
        "Edge",
        "Application",
        "msedge.exe",
      ),
    process.platform === "win32" &&
      path.join(
        process.env.LocalAppData || "",
        "Microsoft",
        "Edge",
        "Application",
        "msedge.exe",
      ),
    process.platform === "win32" &&
      path.join(
        process.env.ProgramFiles || "",
        "Google",
        "Chrome",
        "Application",
        "chrome.exe",
      ),
    process.platform === "win32" &&
      path.join(
        process.env["ProgramFiles(x86)"] || "",
        "Google",
        "Chrome",
        "Application",
        "chrome.exe",
      ),
    process.platform === "win32" &&
      path.join(
        process.env.LocalAppData || "",
        "Google",
        "Chrome",
        "Application",
        "chrome.exe",
      ),
    process.platform === "darwin" &&
      "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    process.platform === "darwin" &&
      "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    process.platform === "linux" && "/usr/bin/google-chrome",
    process.platform === "linux" && "/usr/bin/chromium",
    process.platform === "linux" && "/usr/bin/chromium-browser",
    process.platform === "linux" && "/usr/bin/microsoft-edge",
  ].filter(Boolean);

  return candidates.find((candidate) => fs.existsSync(candidate));
}

async function waitForHttp(url, timeoutMs = 30000) {
  const startedAt = Date.now();
  let lastError = "";
  while (Date.now() - startedAt < timeoutMs) {
    try {
      await new Promise((resolve, reject) => {
        const req = http.get(url, (res) => {
          res.resume();
          res.statusCode && res.statusCode < 500
            ? resolve()
            : reject(new Error(`HTTP ${res.statusCode}`));
        });
        req.setTimeout(3000, () => {
          req.destroy(new Error("timeout"));
        });
        req.on("error", reject);
      });
      return;
    } catch (error) {
      lastError = error.message;
      await delay(500);
    }
  }
  throw new Error(
    `Vite dev server did not become ready at ${url}: ${lastError}`,
  );
}

async function findOpenPort() {
  const configuredPort = envInt(process.env.BROWSER_E2E_PORT);
  if (configuredPort && configuredPort > 0) return configuredPort;

  return await new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, HOST, () => {
      const address = server.address();
      const port = typeof address === "object" && address ? address.port : 0;
      server.close(() => resolve(port));
    });
  });
}

function startViteServer(port) {
  const output = [];
  const viteCli = path.join(
    FRONTEND_DIR,
    "node_modules",
    "vite",
    "bin",
    "vite.js",
  );
  const child = spawn(
    process.execPath,
    [
      viteCli,
      "--host",
      HOST,
      "--port",
      String(port),
      "--strictPort",
      "--bypass-lock",
    ],
    {
      cwd: FRONTEND_DIR,
      env: { ...process.env, VITE_API_URL: BACKEND_API_URL },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );

  child.stdout.on("data", (data) => output.push(data.toString()));
  child.stderr.on("data", (data) => output.push(data.toString()));

  return {
    child,
    output,
    stop: async () => {
      if (child.exitCode !== null) return;
      child.kill();
      await new Promise((resolve) => child.once("exit", resolve));
    },
  };
}

function success(data) {
  return {
    success: true,
    data,
  };
}

async function postJson(request) {
  const body = request.postData() || "{}";
  try {
    return JSON.parse(body);
  } catch {
    return {};
  }
}

async function setupApiMocks(page) {
  const state = {
    novels: [],
    chapters: [],
    exportFormats: [],
    publishReadinessCalls: 0,
    calibrationRecords: [],
    saveCount: 0,
    selfCheckRequests: [],
    selfCheckBatchExecutions: [],
    revisionDraftRequests: [],
    revisionApplyRequests: [],
    revisionRollbackRequests: [],
    revisionBatchRequests: [],
    revisionBatchStatusRequests: [],
    revisionBatchCancelRequests: [],
    revisionBatchRetryRequests: [],
    revisionBatchResumeRequests: [],
    revisionBatchUndoItemRequests: [],
    revisionBatchUndoRequests: [],
    qualityRecheckRequests: [],
    revisionBatchRollbackRequests: [],
    characterIssueDraftRequests: [],
    characterIssueApplyRequests: [],
    characterIssueRollbackRequests: [],
    generationPhaseOverviewCalls: 0,
    exposeRecoverableRevisionBatch: false,
    requests: [],
  };

  await page.route("https://fonts.googleapis.com/**", (route) =>
    route.fulfill({
      status: 200,
      contentType: "text/css",
      body: "/* browser e2e uses local fallback fonts */",
    }),
  );
  await page.route("https://fonts.gstatic.com/**", (route) => route.abort());
  await page.route("**/api/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const method = request.method();
    const endpoint = url.pathname.replace(/^\/api/, "") || "/";
    state.requests.push(`${method} ${endpoint}`);

    const reply = (data, status = 200) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(data),
      });

    if (method === "GET" && endpoint === "/novels/") {
      return reply(success(state.novels));
    }

    if (method === "POST" && endpoint === "/novels/") {
      const body = await postJson(request);
      const novel = {
        id: TEST_NOVEL_ID,
        novel_id: TEST_NOVEL_ID,
        title: body.title || "Browser E2E Novel",
        author: body.author || "Codex",
        genre: body.genre || "browser-e2e",
        description: body.description || "",
        created_at: "2026-05-10T00:00:00Z",
      };
      state.novels = [novel];
      return reply(success(novel));
    }

    if (
      method === "GET" &&
      endpoint.includes(`/novels/${TEST_NOVEL_ID}/publish-readiness`)
    ) {
      state.publishReadinessCalls += 1;
      return reply(
        success({
          passed: true,
          score: 94,
          summary: {
            progress_pct: 100,
            written_chapters: 3,
            target_chapters: 3,
            overall_health: 92,
            hook_rate: 80,
            conflict_rate: 75,
            character_count: 1,
            outline_count: 3,
            self_check_count: 3,
            blockers: 0,
            warnings: 0,
            avg_slop_score: 12,
          },
          issues: [],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/novels/${TEST_NOVEL_ID}/publish-calibrations`
    ) {
      const body = await postJson(request);
      state.calibrationRecords.push(body);
      return reply(
        success({
          id: `calibration-${state.calibrationRecords.length}`,
          novel_id: TEST_NOVEL_ID,
          readiness_score: 94,
          readiness_passed: true,
          ...body,
        }),
      );
    }

    if (method === "GET" && endpoint === `/novels/${TEST_NOVEL_ID}`) {
      return reply(success(state.novels[0]));
    }

    if (method === "GET" && endpoint === `/novels/health/${TEST_NOVEL_ID}`) {
      return reply(
        success({
          overall_health: 92,
          progress: {
            progress_pct: 33,
            written_chapters: state.chapters.length,
            total_target: 3,
            avg_words_per_chapter: 1200,
            word_health: "healthy",
          },
          characters: { active: 0, total: 0 },
          foreshadowing: {
            planted: 0,
            resolved: 0,
            overdue: 0,
            health: "healthy",
          },
          quality: { avg_score: 90, trend: "stable" },
          rhythm: { hook_rate: 80, conflict_rate: 75 },
        }),
      );
    }

    if (method === "GET" && endpoint === "/chapters/") {
      return reply(success(state.chapters));
    }

    if (method === "POST" && endpoint === "/chapters/") {
      const body = await postJson(request);
      const chapter = {
        id: TEST_CHAPTER_ID,
        novel_id: TEST_NOVEL_ID,
        chapter_number: body.chapter_number || 1,
        title: body.title || "Chapter 1",
        content: body.content || "",
        word_count: body.content?.length || 0,
        content_version: "browser-e2e-version-1",
        updated_at: "2026-05-10T00:00:00Z",
      };
      state.chapters = [chapter];
      return reply(success(chapter));
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/detail/${TEST_CHAPTER_ID}`
    ) {
      return reply(success(state.chapters[0]));
    }

    if (
      method === "PUT" &&
      endpoint === `/chapters/detail/${TEST_CHAPTER_ID}`
    ) {
      const body = await postJson(request);
      state.saveCount += 1;
      state.chapters[0] = {
        ...state.chapters[0],
        ...body,
        content_version: "browser-e2e-version-2",
        updated_at: "2026-05-10T00:00:00Z",
      };
      return reply(success(state.chapters[0]));
    }

    if (method === "GET" && endpoint === `/chapters/export/${TEST_NOVEL_ID}`) {
      const format = url.searchParams.get("format") || "txt";
      state.exportFormats.push(format);
      return reply(
        success({
          content: `${state.novels[0]?.title || "Novel"}\n\n${state.chapters[0]?.content || ""}`,
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/novels/${TEST_NOVEL_ID}/publish-export`
    ) {
      const format = url.searchParams.get("format") || "txt";
      state.exportFormats.push(`publish-${format}`);
      return reply(
        success({
          ready: true,
          readiness: {
            passed: true,
            score: 94,
            summary: { blockers: 0, warnings: 0 },
            issues: [],
          },
          export: {
            format,
            filename: `Browser E2E Novel.${format === "markdown" ? "md" : format}`,
            mime_type: format === "json" ? "application/json" : "text/plain",
            content: `${state.novels[0]?.title || "Novel"}\n\n${state.chapters[0]?.content || ""}`,
            metadata: {
              total_chapters: state.chapters.length,
              total_words: state.chapters.reduce(
                (sum, chapter) => sum + (chapter.word_count || 0),
                0,
              ),
            },
          },
        }),
      );
    }

    if (method === "GET" && endpoint === "/generator/checkpoints") {
      return reply(success([]));
    }

    if (method === "GET" && endpoint === "/generator/task-snapshots") {
      const items =
        state.novels.length > 0
          ? [
              {
                task_id: "browser-e2e-generation",
                task_type: "generation",
                source: "generation_task",
                novel_id: TEST_NOVEL_ID,
                status: "completed",
                is_terminal: true,
                persisted: true,
                recovered_from_db: false,
                progress_percent: 100,
                summary: {
                  current_chapter: 3,
                  total_chapters: 3,
                  completed_chapters: 3,
                  failed_chapters: 0,
                  completed_chapter_numbers: [1, 2, 3],
                  failed_chapter_numbers: [],
                  event_count: 2,
                  warning_count: 0,
                  error_count: 0,
                },
                controls: {
                  can_cancel: false,
                  can_pause: false,
                  can_resume: false,
                  can_retry: false,
                },
                timestamps: {
                  updated_at: "2026-05-11T00:15:00Z",
                },
                routes: {
                  status: "/api/generator/status/browser-e2e-generation",
                },
                content_included: false,
              },
              {
                task_id: "browser-e2e-revision-batch-1",
                task_type: "low_score_revision_batch",
                source: "chapter_revision_batch",
                novel_id: TEST_NOVEL_ID,
                status: "completed_with_issues",
                is_terminal: true,
                progress_percent: 50,
                summary: {
                  total_items: 2,
                  completed_count: 1,
                  failed_count: 1,
                  skipped_count: 0,
                  pending_count: 0,
                  llm_calls_performed: 2,
                  max_llm_calls: 4,
                },
                controls: {
                  can_cancel: false,
                  can_pause: false,
                  can_resume: false,
                  can_retry: true,
                },
                timestamps: {
                  updated_at: "2026-05-11T00:16:00Z",
                },
                routes: {
                  status:
                    "/api/chapters/revision-batches/browser-e2e-revision-batch-1",
                  retry:
                    "/api/chapters/revision-batches/browser-e2e-revision-batch-1/retry-failed",
                },
                content_included: false,
              },
            ]
          : [];
      return reply(
        success({
          items,
          summary: {
            total: items.length,
            generation_count: items.filter(
              (item) => item.task_type === "generation",
            ).length,
            revision_batch_count: items.filter(
              (item) => item.task_type === "low_score_revision_batch",
            ).length,
            content_included: false,
          },
          content_included: false,
        }),
      );
    }

    if (method === "GET" && endpoint === "/generator/task-events") {
      const limit = Number(url.searchParams.get("limit") || 6);
      const offset = Number(url.searchParams.get("offset") || 0);
      const allEvents =
        state.novels.length > 0
          ? [
              {
                id: "generation:event:completed",
                source: "generation_task_event",
                task_type: "generation",
                task_id: "browser-e2e-generation",
                novel_id: TEST_NOVEL_ID,
                event_type: "task_completed",
                severity: "info",
                chapter_number: 3,
                message: "Mock generation completed",
                created_at: "2026-05-11T00:17:00Z",
                content_included: false,
              },
              {
                id: "revision:event:item-failed",
                source: "chapter_revision_batch_item",
                task_type: "low_score_revision_batch",
                task_id: "browser-e2e-revision-batch-1",
                novel_id: TEST_NOVEL_ID,
                event_type: "revision_item_failed",
                severity: "error",
                chapter_number: 2,
                message: "Browser E2E Chapter 2 revision failed",
                created_at: "2026-05-11T00:16:30Z",
                content_included: false,
              },
              {
                id: "generation:event:chapter-2",
                source: "generation_task_event",
                task_type: "generation",
                task_id: "browser-e2e-generation",
                novel_id: TEST_NOVEL_ID,
                event_type: "chapter_completed",
                severity: "info",
                chapter_number: 2,
                message: "Mock chapter 2 completed",
                created_at: "2026-05-11T00:16:00Z",
                content_included: false,
              },
              {
                id: "generation:event:chapter-1",
                source: "generation_task_event",
                task_type: "generation",
                task_id: "browser-e2e-generation",
                novel_id: TEST_NOVEL_ID,
                event_type: "chapter_completed",
                severity: "info",
                chapter_number: 1,
                message: "Mock chapter 1 completed",
                created_at: "2026-05-11T00:15:30Z",
                content_included: false,
              },
              {
                id: "revision:event:running",
                source: "chapter_revision_batch_event",
                task_type: "low_score_revision_batch",
                task_id: "browser-e2e-revision-batch-1",
                novel_id: TEST_NOVEL_ID,
                event_type: "revision_item_running",
                severity: "info",
                chapter_number: 2,
                message: "Browser E2E Chapter 2 revision running",
                created_at: "2026-05-11T00:15:00Z",
                content_included: false,
              },
              {
                id: "revision:event:prepared",
                source: "chapter_revision_batch_event",
                task_type: "low_score_revision_batch",
                task_id: "browser-e2e-revision-batch-1",
                novel_id: TEST_NOVEL_ID,
                event_type: "revision_batch_prepared",
                severity: "info",
                message: "Browser E2E revision batch prepared",
                created_at: "2026-05-11T00:14:30Z",
                content_included: false,
              },
              {
                id: "generation:event:started",
                source: "generation_task_event",
                task_type: "generation",
                task_id: "browser-e2e-generation",
                novel_id: TEST_NOVEL_ID,
                event_type: "task_started",
                severity: "info",
                message: "Mock generation started",
                created_at: "2026-05-11T00:14:00Z",
                content_included: false,
              },
            ]
          : [];
      const events = allEvents.slice(offset, offset + limit);
      return reply(
        success({
          events,
          summary: {
            event_count: events.length,
            total_event_count: allEvents.length,
            generation_event_count: events.filter(
              (event) => event.task_type === "generation",
            ).length,
            revision_batch_event_count: events.filter(
              (event) => event.task_type === "low_score_revision_batch",
            ).length,
            error_count: events.filter((event) => event.severity === "error")
              .length,
            warning_count: events.filter(
              (event) => event.severity === "warning",
            ).length,
            content_included: false,
          },
          pagination: {
            limit,
            offset,
            returned_count: events.length,
            total_count: allEvents.length,
            has_more: offset + limit < allEvents.length,
            next_offset:
              offset + limit < allEvents.length ? offset + events.length : null,
          },
          content_included: false,
        }),
      );
    }

    if (method === "GET" && endpoint === "/generator/task-monitor") {
      const hasTasks = state.novels.length > 0;
      return reply(
        success({
          health: hasTasks
            ? {
                level: "error",
                label: "需要处理",
                message: "1 个任务异常，1 条错误事件",
              }
            : {
                level: "ok",
                label: "稳定",
                message: "暂无需要处理的后台任务",
              },
          summary: {
            total_tasks: hasTasks ? 2 : 0,
            active_tasks: 0,
            terminal_tasks: hasTasks ? 2 : 0,
            generation_tasks: hasTasks ? 1 : 0,
            revision_batch_tasks: hasTasks ? 1 : 0,
            failed_tasks: hasTasks ? 1 : 0,
            stale_tasks: 0,
            recoverable_tasks: 0,
            leased_tasks: 0,
            actionable_tasks: hasTasks ? 1 : 0,
            error_events: hasTasks ? 1 : 0,
            warning_events: 0,
            recent_event_count: hasTasks ? 2 : 0,
            content_included: false,
          },
          attention_items: hasTasks
            ? [
                {
                  id: "monitor:low_score_revision_batch:browser-e2e-revision-batch-1",
                  task_id: "browser-e2e-revision-batch-1",
                  task_type: "low_score_revision_batch",
                  status: "completed_with_issues",
                  severity: "error",
                  reasons: ["失败待处理", "可重试"],
                  message: "Browser E2E revision batch needs retry",
                  content_included: false,
                },
              ]
            : [],
          recent_problem_events: [],
          content_included: false,
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint ===
        "/generator/task-snapshots/low_score_revision_batch/browser-e2e-revision-batch-1"
    ) {
      return reply(
        success({
          task_id: "browser-e2e-revision-batch-1",
          task_type: "low_score_revision_batch",
          content_included: false,
          detail: {
            summary: {
              total_items: 2,
              completed_count: 1,
              failed_count: 1,
              pending_count: 0,
            },
            items: [
              {
                chapter_id: "browser-e2e-chapter-2",
                chapter_number: 2,
                title: "Browser E2E Chapter 2",
                execution_status: "failed",
                error: "RuntimeError: details redacted",
                retryable: true,
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
            ],
          },
          safeguards: {
            metadata_only: true,
            manuscript_content_returned: false,
            draft_content_returned: false,
            raw_self_check_returned: false,
          },
        }),
      );
    }

    if (method === "POST" && endpoint === "/generator/start") {
      return reply(
        success({
          task_id: "browser-e2e-generation",
          message: "Mock generation started",
          generation_mode: "sequential",
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === "/generator/status/browser-e2e-generation"
    ) {
      return reply(
        success({
          task_id: "browser-e2e-generation",
          status: "completed",
          progress_percent: 100,
          completed_chapters: 3,
          failed_chapters: 0,
          total_chapters: 3,
          current_chapter: 3,
          estimated_time_remaining: 0,
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === "/generator/tasks/browser-e2e-generation/phase-overview"
    ) {
      state.generationPhaseOverviewCalls += 1;
      return reply(
        success({
          task_id: "browser-e2e-generation",
          status: "completed",
          current_chapter: 3,
          total_chapters: 3,
          completed_chapters: 3,
          failed_chapters: 0,
          retry_count: 1,
          quality_score: 88,
          error_summary: "",
          content_included: false,
          prompt_included: false,
          raw_provider_payload_included: false,
          phases: [
            {
              phase: "prepare_context",
              label: "准备上下文",
              status: "completed",
              duration_ms: 320,
            },
            {
              phase: "generate",
              label: "AI 生成",
              status: "completed",
              duration_ms: 1480,
            },
            {
              phase: "rule_audit",
              label: "规则审查",
              status: "completed",
              duration_ms: 260,
            },
            {
              phase: "quality_check",
              label: "质量检查",
              status: "completed",
              duration_ms: 410,
              overall_score: 88,
              ai_score: 91,
              coherence_score: 86,
              consistency_score: 89,
            },
            {
              phase: "postprocess",
              label: "后处理",
              status: "completed",
              duration_ms: 140,
            },
            {
              phase: "save",
              label: "保存完成",
              status: "completed",
              duration_ms: 190,
            },
          ],
        }),
      );
    }

    if (method === "GET" && endpoint === `/characters/`) {
      if (url.searchParams.get("novel_id") !== TEST_NOVEL_ID) {
        return reply(success([]));
      }
      return reply(
        success([
          {
            id: "browser-e2e-character-lin-jin",
            novel_id: TEST_NOVEL_ID,
            name: "林烬",
            role: "protagonist",
            gender: "男",
            age: "19",
            personality: "冷静、克制，但在禁术线索前会冒险。",
            appearance: "黑衣、左眼有旧伤。",
            background: "失落宗门幸存者。",
            relationships: "沈璃:盟友;莫长老:师承",
          },
          {
            id: "browser-e2e-character-shen-li",
            novel_id: TEST_NOVEL_ID,
            name: "沈璃",
            role: "supporting",
            gender: "女",
            age: "18",
            personality: "谨慎、敏锐，负责校验林烬的判断。",
            appearance: "银簪青衣。",
            background: "边城医馆学徒。",
            relationships: "林烬:盟友",
          },
          {
            id: "browser-e2e-character-mo",
            novel_id: TEST_NOVEL_ID,
            name: "莫长老",
            role: "supporting",
            gender: "男",
            age: "72",
            personality: "严苛、守旧，已在第二章确认死亡。",
            appearance: "灰袍白须。",
            background: "前任藏书阁长老。",
            relationships: "林烬:师承",
          },
        ]),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/characters/status/${TEST_NOVEL_ID}`
    ) {
      return reply(
        success([
          {
            id: "browser-e2e-status-lin-jin",
            name: "林烬",
            role: "主角",
            has_dynamic_status: true,
            status: {
              current_goal: "找回赤纹封印",
              location: "黑水镇藏书楼",
              emotional_state: "坚定",
              ability_status: "受伤",
              relationship_changes: "与沈璃建立临时同盟",
              chapter_number: 2,
              source: "auto_extracted",
            },
          },
          {
            id: "browser-e2e-status-shen-li",
            name: "沈璃",
            role: "配角",
            has_dynamic_status: true,
            status: {
              current_goal: "核对禁术残页",
              location: "黑水镇医馆",
              emotional_state: "紧张",
              ability_status: "增强",
              relationship_changes: "开始信任林烬",
              chapter_number: 2,
              source: "manual",
            },
          },
          {
            id: "browser-e2e-status-mo",
            name: "莫长老",
            role: "配角",
            has_dynamic_status: false,
            status: {},
          },
        ]),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/character-issues/${TEST_NOVEL_ID}`
    ) {
      return reply(
        success({
          total_chapters: 2,
          chapters_with_issues: 2,
          chapters_with_critical: 1,
          total_issues: 3,
          chapters: [
            {
              chapter_number: 1,
              title: "黑水镇初遇",
              has_issues: true,
              has_critical: false,
              issues_count: 1,
              issues: [
                {
                  type: "personality_mutation",
                  severity: "warning",
                  description: "林烬在没有铺垫的情况下突然从克制转为莽撞。",
                  suggestion: "补一段他看到赤纹线索后的内心判断。",
                },
              ],
            },
            {
              chapter_number: 2,
              title: "藏书楼余火",
              has_issues: true,
              has_critical: true,
              issues_count: 2,
              issues: [
                {
                  type: "dead_character_active",
                  severity: "critical",
                  description: "莫长老已确认死亡，但后文仍主动交代线索。",
                  suggestion: "改为林烬通过遗留手札获得线索。",
                },
                {
                  type: "dynamic_state_conflict",
                  severity: "warning",
                  description: "沈璃上一章位于医馆，本章未转场就出现在藏书楼。",
                  suggestion: "增加一处赶往藏书楼的过渡。",
                },
              ],
            },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/character-issues/${TEST_NOVEL_ID}/revision-draft`
    ) {
      const body = await postJson(request);
      state.characterIssueDraftRequests.push(body);
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          chapter_number: body.chapter_number || 2,
          issue_type: body.issue_type,
          issue_description: body.issue_description,
          draft_only: true,
          saved: false,
          original_word_count: 1280,
          draft_word_count: 1312,
          draft_content:
            "林烬没有再听见莫长老的声音。他只在焦黑书案下找到半页手札，墨迹断续，却正好指向赤纹封印的下一处线索。",
          safeguards: {
            requires_manual_apply: true,
            original_content_included: false,
            raw_provider_payload_included: false,
          },
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/character-issues/${TEST_NOVEL_ID}/revision-apply`
    ) {
      const body = await postJson(request);
      state.characterIssueApplyRequests.push(body);
      return reply(
        success({
          revision_id: "browser-e2e-character-revision-1",
          novel_id: TEST_NOVEL_ID,
          chapter_number: body.chapter_number || 2,
          saved: true,
          draft_applied: true,
          snapshot_created: true,
          rollback_available: true,
          content_included: false,
          raw_provider_payload_included: false,
          applied_at: "2026-05-10T00:25:00Z",
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/detail/${TEST_CHAPTER_ID}/quality-recheck`
    ) {
      const body = await postJson(request);
      state.qualityRecheckRequests.push(body);
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          chapter_id: TEST_CHAPTER_ID,
          chapter_number: 1,
          artifact_id: "browser-e2e-reviewed-artifact",
          report_id: "browser-e2e-quality-report",
          overall_score: 72,
          quality_dimensions: [
            {
              dimension_key: "logic",
              score: null,
              status: "warning",
              issue_count: 1,
            },
            {
              dimension_key: "character",
              score: 86,
              status: "pass",
              issue_count: 0,
            },
          ],
          self_check: {
            overall_rating: "PARTIAL",
            overall_score: 72,
            fail_count: 0,
            partial_count: 1,
            pass_count: 2,
            saved: true,
          },
          revision_target: {
            chapter_number: 1,
            artifact_id: "browser-e2e-reviewed-artifact",
            dimension_keys: ["logic"],
          },
          llm_called: true,
          content_included: false,
          raw_result_included: false,
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        "/chapters/revision-batches/browser-e2e-revision-batch-1/items/1/undo"
    ) {
      const body = await postJson(request);
      state.revisionBatchUndoItemRequests.push(body);
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          status: "rolled_back",
          items: [
            { chapter_number: 1, title: "Chapter 1", status: "rolled_back" },
            { chapter_number: 2, title: "Chapter 2", status: "applied" },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        `/chapters/revision-batches/browser-e2e-revision-batch-1/undo`
    ) {
      const body = await postJson(request);
      state.revisionBatchUndoRequests.push(body);
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          status: "rolled_back",
          items: [
            { chapter_number: 1, title: "Chapter 1", status: "rolled_back" },
            { chapter_number: 2, title: "Chapter 2", status: "rolled_back" },
          ],
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/foreshadows/${TEST_NOVEL_ID}`
    ) {
      return reply(success([]));
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/foreshadows-urgent/${TEST_NOVEL_ID}`
    ) {
      return reply(success([]));
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/self-check-plan/${TEST_NOVEL_ID}`
    ) {
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          novel_title: state.novels[0]?.title || "Browser E2E Novel",
          llm_calls: false,
          content_included: false,
          summary: {
            total_chapters: 3,
            checked_count: 2,
            coverage_pct: 66.7,
            missing_count: 1,
            invalid_count: 0,
            low_score_count: 1,
            ok_count: 1,
            min_required_score: 75,
            needs_action: true,
          },
          latest_revision_batch: state.exposeRecoverableRevisionBatch
            ? {
                batch_id: "browser-e2e-revision-batch-1",
                novel_id: TEST_NOVEL_ID,
                status: "running",
                recoverable: true,
                llm_calls: true,
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
                created_at: "2026-05-10T00:00:00Z",
                updated_at: "2026-05-10T00:00:00Z",
                summary: {
                  total_items: 2,
                  completed_count: 1,
                  failed_count: 0,
                  skipped_count: 0,
                  pending_count: 1,
                  estimated_llm_calls: 4,
                  llm_calls_performed: 2,
                  max_llm_calls: 4,
                  auto_apply: true,
                  rerun_self_check: true,
                  rollback_available_count: 1,
                  passed_count: 1,
                },
                results: [
                  {
                    chapter_id: TEST_CHAPTER_ID,
                    chapter_number: 1,
                    title: "Chapter 1",
                    status_before: "low_score",
                    execution_status: "completed",
                    revision_id: "browser-e2e-batch-revision-1",
                    rollback_available: true,
                    passed_after_apply: true,
                    overall_score_before: 62,
                    overall_score_after: 92,
                    overall_rating_after: "PASS",
                    content_included: false,
                    draft_content_included: false,
                    check_result_included: false,
                  },
                  {
                    chapter_id: "browser-e2e-chapter-2",
                    chapter_number: 2,
                    title: "Chapter 2",
                    status_before: "low_score",
                    execution_status: "pending",
                    revision_id: "",
                    rollback_available: false,
                    passed_after_apply: false,
                    overall_score_before: 64,
                    overall_score_after: null,
                    overall_rating_after: "",
                    content_included: false,
                    draft_content_included: false,
                    check_result_included: false,
                  },
                ],
              }
            : null,
          actions: [
            {
              type: "run_missing_self_checks",
              label: "补齐缺失自检",
              count: 1,
              requires_llm: true,
            },
            {
              type: "revise_low_score_chapters",
              label: "修订低分章节",
              count: 1,
              requires_llm: false,
            },
          ],
          chapters: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              word_count: 1234,
              checked_at: "2026-05-10T00:00:00Z",
              overall_rating: "good",
              overall_score: 62,
              status: "low_score",
              reason: "self_check_low_score",
              action: {
                type: "revise_and_rerun_self_check",
                label: "修订后重跑自检",
                requires_llm: true,
              },
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              word_count: 1100,
              checked_at: "2026-05-10T00:00:00Z",
              overall_rating: "bad",
              overall_score: 85,
              status: "ok",
              reason: "self_check_ok",
              action: {
                type: "review_self_check",
                label: "查看自检结果",
                requires_llm: false,
              },
            },
            {
              chapter_id: "browser-e2e-chapter-3",
              chapter_number: 3,
              title: "Chapter 3",
              word_count: 900,
              checked_at: null,
              overall_rating: "",
              overall_score: null,
              status: "missing",
              reason: "self_check_missing",
              action: {
                type: "run_missing_self_checks",
                label: "运行章节自检",
                requires_llm: true,
              },
            },
          ],
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/self-check-queue/${TEST_NOVEL_ID}`
    ) {
      const actionType = url.searchParams.get("action_type") || "all";
      const status =
        actionType === "revise_low_score_chapters" ? "low_score" : "missing";
      const items =
        status === "low_score"
          ? [
              {
                chapter_id: TEST_CHAPTER_ID,
                chapter_number: 1,
                title: "Chapter 1",
                status,
                next_step_label: "修订后重跑自检",
                target: `/editor?novel_id=${TEST_NOVEL_ID}&chapter_id=${TEST_CHAPTER_ID}`,
                llm_required_for_next_step: false,
                requires_revision: true,
              },
              {
                chapter_id: "browser-e2e-chapter-2",
                chapter_number: 2,
                title: "Chapter 2",
                status,
                next_step_label: "修订后重跑自检",
                target: `/editor?novel_id=${TEST_NOVEL_ID}&chapter_id=browser-e2e-chapter-2`,
                llm_required_for_next_step: false,
                requires_revision: true,
              },
            ]
          : [
              {
                chapter_id: TEST_CHAPTER_ID,
                chapter_number: 1,
                title: "Chapter 1",
                status,
                next_step_label: "运行章节自检",
                target: `/editor?novel_id=${TEST_NOVEL_ID}&chapter_id=${TEST_CHAPTER_ID}`,
                llm_required_for_next_step: true,
                requires_revision: false,
              },
            ];
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          action_type: actionType,
          llm_calls: false,
          content_included: false,
          dry_run: true,
          summary: {
            total_items: items.length,
            estimated_llm_calls: status === "low_score" ? 0 : 1,
            estimated_revision_llm_calls:
              status === "low_score" ? items.length * 2 : 0,
            estimated_total_llm_calls:
              status === "low_score" ? items.length * 2 : 1,
            revision_count: status === "low_score" ? items.length : 0,
            requires_user_confirmation: true,
            first_chapter_number: 1,
            first_status: status,
          },
          items,
          safeguards: {
            no_llm_calls: true,
            no_content_returned: true,
            requires_explicit_execution: true,
          },
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        `/chapters/self-check-queue/${TEST_NOVEL_ID}/revision-batch/start`
    ) {
      const body = await postJson(request);
      state.revisionBatchRequests.push(body);
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          novel_id: TEST_NOVEL_ID,
          status: "pending",
          llm_calls: false,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 0,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 2,
            estimated_llm_calls: 4,
            llm_calls_performed: 0,
            max_llm_calls: body.max_llm_calls || 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 0,
            passed_count: 0,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 62,
              overall_score_after: null,
              overall_rating_after: "",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 64,
              overall_score_after: null,
              overall_rating_after: "",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === "/chapters/revision-batches/browser-e2e-revision-batch-1"
    ) {
      state.revisionBatchStatusRequests.push(endpoint);
      const statusCall = state.revisionBatchStatusRequests.length;
      if (
        state.exposeRecoverableRevisionBatch &&
        !state.revisionBatchResumeRequests.length
      ) {
        return reply(
          success({
            batch_id: "browser-e2e-revision-batch-1",
            novel_id: TEST_NOVEL_ID,
            status: "running",
            recoverable: true,
            llm_calls: true,
            content_included: false,
            draft_content_included: false,
            check_result_included: false,
            summary: {
              total_items: 2,
              completed_count: 1,
              failed_count: 0,
              skipped_count: 0,
              pending_count: 1,
              estimated_llm_calls: 4,
              llm_calls_performed: 2,
              max_llm_calls: 4,
              auto_apply: true,
              rerun_self_check: true,
              rollback_available_count: 1,
              passed_count: 1,
            },
            results: [
              {
                chapter_id: TEST_CHAPTER_ID,
                chapter_number: 1,
                title: "Chapter 1",
                status_before: "low_score",
                execution_status: "completed",
                revision_id: "browser-e2e-batch-revision-1",
                rollback_available: true,
                passed_after_apply: true,
                overall_score_before: 62,
                overall_score_after: 92,
                overall_rating_after: "PASS",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
              {
                chapter_id: "browser-e2e-chapter-2",
                chapter_number: 2,
                title: "Chapter 2",
                status_before: "low_score",
                execution_status: "pending",
                revision_id: "",
                rollback_available: false,
                passed_after_apply: false,
                overall_score_before: 64,
                overall_score_after: null,
                overall_rating_after: "",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
            ],
          }),
        );
      }
      if (state.revisionBatchRetryRequests.length && statusCall >= 3) {
        return reply(
          success({
            batch_id: "browser-e2e-revision-batch-1",
            novel_id: TEST_NOVEL_ID,
            status: "completed",
            llm_calls: true,
            content_included: false,
            draft_content_included: false,
            check_result_included: false,
            summary: {
              total_items: 2,
              completed_count: 2,
              failed_count: 0,
              skipped_count: 0,
              pending_count: 0,
              estimated_llm_calls: 4,
              llm_calls_performed: 4,
              max_llm_calls: 4,
              auto_apply: true,
              rerun_self_check: true,
              rollback_available_count: 2,
              passed_count: 2,
            },
            results: [
              {
                chapter_id: TEST_CHAPTER_ID,
                chapter_number: 1,
                title: "Chapter 1",
                status_before: "low_score",
                execution_status: "completed",
                revision_id: "browser-e2e-batch-revision-1",
                rollback_available: true,
                passed_after_apply: true,
                overall_score_before: 62,
                overall_score_after: 92,
                overall_rating_after: "PASS",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
              {
                chapter_id: "browser-e2e-chapter-2",
                chapter_number: 2,
                title: "Chapter 2",
                status_before: "low_score",
                execution_status: "completed",
                revision_id: "browser-e2e-batch-revision-2",
                rollback_available: true,
                passed_after_apply: true,
                overall_score_before: 64,
                overall_score_after: 90,
                overall_rating_after: "PASS",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
            ],
          }),
        );
      }
      if (statusCall === 1) {
        return reply(
          success({
            batch_id: "browser-e2e-revision-batch-1",
            novel_id: TEST_NOVEL_ID,
            status: "completed_with_issues",
            llm_calls: true,
            content_included: false,
            draft_content_included: false,
            check_result_included: false,
            summary: {
              total_items: 2,
              completed_count: 1,
              failed_count: 1,
              skipped_count: 0,
              pending_count: 0,
              estimated_llm_calls: 4,
              llm_calls_performed: 2,
              max_llm_calls: 4,
              auto_apply: true,
              rerun_self_check: true,
              rollback_available_count: 1,
              passed_count: 1,
            },
            results: [
              {
                chapter_id: TEST_CHAPTER_ID,
                chapter_number: 1,
                title: "Chapter 1",
                status_before: "low_score",
                execution_status: "completed",
                revision_id: "browser-e2e-batch-revision-1",
                rollback_available: true,
                passed_after_apply: true,
                overall_score_before: 62,
                overall_score_after: 92,
                overall_rating_after: "PASS",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
              {
                chapter_id: "browser-e2e-chapter-2",
                chapter_number: 2,
                title: "Chapter 2",
                status_before: "low_score",
                execution_status: "failed",
                revision_id: "",
                rollback_available: false,
                passed_after_apply: false,
                overall_score_before: 64,
                overall_score_after: null,
                overall_rating_after: "",
                error: "RuntimeError: details redacted",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
            ],
          }),
        );
      }
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          novel_id: TEST_NOVEL_ID,
          status: "completed",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 2,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 4,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 2,
            passed_count: 2,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "browser-e2e-batch-revision-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 62,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "browser-e2e-batch-revision-2",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 64,
              overall_score_after: 90,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        "/chapters/revision-batches/browser-e2e-revision-batch-1/retry-failed"
    ) {
      state.revisionBatchRetryRequests.push({});
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          novel_id: TEST_NOVEL_ID,
          status: "pending",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 1,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 1,
            estimated_llm_calls: 4,
            llm_calls_performed: 2,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 1,
            passed_count: 1,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "browser-e2e-batch-revision-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 62,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 64,
              overall_score_after: null,
              overall_rating_after: "",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        "/chapters/revision-batches/browser-e2e-revision-batch-1/resume"
    ) {
      const body = await postJson(request);
      state.revisionBatchResumeRequests.push(body);
      state.exposeRecoverableRevisionBatch = false;
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          novel_id: TEST_NOVEL_ID,
          status: "pending",
          recoverable: false,
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 1,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 1,
            estimated_llm_calls: 4,
            llm_calls_performed: 2,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 1,
            passed_count: 1,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "browser-e2e-batch-revision-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 62,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 64,
              overall_score_after: null,
              overall_rating_after: "",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        "/chapters/revision-batches/browser-e2e-revision-batch-1/cancel"
    ) {
      const body = await postJson(request);
      state.revisionBatchCancelRequests.push(body);
      state.exposeRecoverableRevisionBatch = true;
      return reply(
        success({
          batch_id: "browser-e2e-revision-batch-1",
          novel_id: TEST_NOVEL_ID,
          status: "cancelled",
          llm_calls: false,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 0,
            failed_count: 0,
            skipped_count: 2,
            pending_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 0,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 0,
            passed_count: 0,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "skipped",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 62,
              overall_score_after: null,
              overall_rating_after: "",
              error: "cancelled_by_user",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "browser-e2e-chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "skipped",
              revision_id: "",
              rollback_available: false,
              passed_after_apply: false,
              overall_score_before: 64,
              overall_score_after: null,
              overall_rating_after: "",
              error: "cancelled_by_user",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/self-check-queue/${TEST_NOVEL_ID}/execute`
    ) {
      const body = await postJson(request);
      state.selfCheckBatchExecutions.push(body);
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          action_type: body.action_type || "run_missing_self_checks",
          llm_calls: true,
          content_included: false,
          dry_run: false,
          summary: {
            total_items: 1,
            executable_items: 1,
            completed_count: 1,
            failed_count: 0,
            skipped_count: 0,
            llm_calls_performed: 1,
            max_llm_calls: body.max_llm_calls || 1,
            content_returned: false,
          },
          results: [
            {
              chapter_id: TEST_CHAPTER_ID,
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "missing",
              execution_status: "completed",
              saved: true,
              overall_rating: "PASS",
              overall_score: 92,
              llm_call_performed: true,
              content_included: false,
              check_result_included: false,
            },
          ],
          safeguards: {
            content_returned: false,
            check_result_returned: false,
          },
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/self-check-queue/${TEST_NOVEL_ID}/revision-draft`
    ) {
      const body = await postJson(request);
      state.revisionDraftRequests.push(body);
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          chapter_id: TEST_CHAPTER_ID,
          chapter_number: body.chapter_number || 1,
          title: "Chapter 1",
          status_before: "low_score",
          overall_score_before: 62,
          overall_rating_before: "bad",
          llm_calls: true,
          saved: false,
          draft_only: true,
          original_content_included: false,
          check_result_included: false,
          draft_content_included: true,
          original_word_count: 77,
          draft_word_count: 48,
          draft_content:
            "这是浏览器验收用的低分章节修订草稿，只展示给用户确认，不自动覆盖正文。",
          safeguards: {
            does_not_overwrite_chapter: true,
            requires_manual_apply: true,
            rerun_self_check_after_apply: true,
          },
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/chapters/self-check-queue/${TEST_NOVEL_ID}/revision-apply`
    ) {
      const body = await postJson(request);
      state.revisionApplyRequests.push(body);
      state.chapters[0] = {
        ...state.chapters[0],
        content: body.draft_content,
        word_count: body.draft_content?.length || 0,
        updated_at: "2026-05-10T00:10:00Z",
      };
      return reply(
        success({
          revision_id: "browser-e2e-revision-1",
          novel_id: TEST_NOVEL_ID,
          chapter_id: TEST_CHAPTER_ID,
          chapter_number: body.chapter_number || 1,
          title: "Chapter 1",
          status_before: "low_score",
          status_after_apply: "ok",
          saved: true,
          draft_applied: true,
          snapshot_created: true,
          rollback_available: true,
          rerun_self_check: true,
          self_check_status: "completed",
          self_check: {
            overall_rating: "PASS",
            overall_score: 92,
            saved: true,
          },
          passed_after_apply: true,
          min_required_score: 75,
          llm_calls: true,
          content_included: false,
          original_content_included: false,
          draft_content_included: false,
          check_result_included: false,
          word_count_before: REVISION_CONTENT.length,
          word_count_after: body.draft_content?.length || 0,
          applied_at: "2026-05-10T00:10:00Z",
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === "/chapters/revisions/browser-e2e-revision-1/rollback"
    ) {
      const body = await postJson(request);
      state.revisionRollbackRequests.push(body);
      state.chapters[0] = {
        ...state.chapters[0],
        content: REVISION_CONTENT,
        word_count: REVISION_CONTENT.length,
        updated_at: "2026-05-10T00:15:00Z",
      };
      return reply(
        success({
          revision_id: "browser-e2e-revision-1",
          novel_id: TEST_NOVEL_ID,
          chapter_id: TEST_CHAPTER_ID,
          chapter_number: 1,
          title: "Chapter 1",
          rolled_back: true,
          status: "rolled_back",
          self_check_restored: true,
          llm_calls: false,
          content_included: false,
          original_content_included: false,
          restored_content_included: false,
          draft_content_included: false,
          check_result_included: false,
          restored_word_count: REVISION_CONTENT.length,
          rolled_back_at: "2026-05-10T00:15:00Z",
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint ===
        "/chapters/revisions/browser-e2e-character-revision-1/rollback"
    ) {
      const body = await postJson(request);
      state.characterIssueRollbackRequests.push(body);
      return reply(
        success({
          revision_id: "browser-e2e-character-revision-1",
          novel_id: TEST_NOVEL_ID,
          chapter_number: 2,
          rolled_back: true,
          status: "rolled_back",
          llm_calls: false,
          content_included: false,
          draft_content_included: false,
          raw_provider_payload_included: false,
          rolled_back_at: "2026-05-10T00:30:00Z",
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === "/chapters/revisions/browser-e2e-batch-revision-1/rollback"
    ) {
      const body = await postJson(request);
      state.revisionBatchRollbackRequests.push(body);
      return reply(
        success({
          revision_id: "browser-e2e-batch-revision-1",
          novel_id: TEST_NOVEL_ID,
          chapter_id: TEST_CHAPTER_ID,
          chapter_number: 1,
          title: "Chapter 1",
          rolled_back: true,
          status: "rolled_back",
          self_check_restored: true,
          llm_calls: false,
          content_included: false,
          check_result_included: false,
          restored_word_count: REVISION_CONTENT.length,
          rolled_back_at: "2026-05-10T00:20:00Z",
        }),
      );
    }

    if (
      method === "GET" &&
      endpoint === `/chapters/detail/${TEST_CHAPTER_ID}/evidence-chain`
    ) {
      return reply(
        success({
          novel_id: TEST_NOVEL_ID,
          chapter_number: 1,
          status: "linked",
          has_manuscript: true,
          has_reviewed_candidate: true,
          artifacts: [
            {
              id: "browser-e2e-reviewed-artifact",
              artifact_type: "reviewed_candidate",
              status: "approved",
              content_sha256: "a".repeat(64),
              created_at: "2026-05-10T00:00:00Z",
            },
            {
              id: "browser-e2e-manuscript-artifact",
              artifact_type: "manuscript",
              status: "applied",
              content_sha256: "b".repeat(64),
              created_at: "2026-05-10T00:01:00Z",
            },
          ],
          relations: [],
          quality_report: {
            artifact_id: "browser-e2e-reviewed-artifact",
            overall_score: 72,
            dimensions: [],
          },
        }),
      );
    }

    if (method === "GET" && endpoint.startsWith("/presets/world-settings/")) {
      return reply(
        success({ template: "Mock world setting", power_system: "Mock rules" }),
      );
    }

    if (method === "POST" && endpoint === "/ai/generate-chapter") {
      return reply(success({ content: GENERATED_CONTENT }));
    }

    if (method === "POST" && endpoint === "/ai/self-check") {
      const body = await postJson(request);
      state.selfCheckRequests.push(body);
      return reply(
        success({
          check_result: "目标明确 PASS\n综合判定 PASS",
          overall_rating: "PASS",
          overall_score: 92,
          fail_count: 0,
          partial_count: 0,
          pass_count: 2,
          saved: Boolean(body.novel_id && body.auto_save),
        }),
      );
    }

    if (
      method === "POST" &&
      endpoint === `/novels/${TEST_NOVEL_ID}/export-epub`
    ) {
      state.exportFormats.push("epub");
      return reply(success({ file_path: "output/browser-e2e.epub" }));
    }

    if (
      method === "POST" &&
      endpoint === `/novels/${TEST_NOVEL_ID}/export-pdf`
    ) {
      state.exportFormats.push("pdf");
      return reply(success({ file_path: "output/browser-e2e.pdf" }));
    }

    if (method === "GET" && endpoint.startsWith("/presets/")) {
      return reply(success({}));
    }

    return reply(success([]));
  });

  return state;
}

async function runBrowserFlow(baseUrl) {
  const executablePath = browserExecutablePath();
  if (!executablePath) {
    throw new Error(
      "No Chrome or Edge executable found. Set BROWSER_EXECUTABLE_PATH to run this check.",
    );
  }

  const downloadsPath = path.join(ROOT_DIR, ".tmp", "browser-e2e-downloads");
  fs.mkdirSync(downloadsPath, { recursive: true });

  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: ["--no-sandbox"],
  });
  const context = await browser.newContext({
    acceptDownloads: true,
    downloadsPath,
  });
  await context.addInitScript(() => {
    window.localStorage.setItem("has_visited", "true");
    class BrowserE2EWebSocket {
      constructor(url) {
        this.url = url;
        this.readyState = 1;
        setTimeout(() => {
          this.onopen?.({});
          if (String(url).includes("/api/ws/generator/")) {
            this.onmessage?.({
              data: JSON.stringify({
                type: "progress_update",
                data: {
                  task_id: "browser-e2e-generation",
                  status: "completed",
                  progress_percent: 100,
                  completed_chapters: 3,
                  failed_chapters: 0,
                  total_chapters: 3,
                  current_chapter: 3,
                  estimated_time_remaining: 0,
                },
              }),
            });
          }
        }, 50);
      }
      send() {}
      close() {
        this.readyState = 3;
        this.onclose?.({});
      }
      addEventListener(type, handler) {
        this[`on${type}`] = handler;
      }
      removeEventListener() {}
    }
    BrowserE2EWebSocket.CONNECTING = 0;
    BrowserE2EWebSocket.OPEN = 1;
    BrowserE2EWebSocket.CLOSING = 2;
    BrowserE2EWebSocket.CLOSED = 3;
    window.WebSocket = BrowserE2EWebSocket;
  });
  const page = await context.newPage();
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));
  page.on("console", (message) => {
    if (["error", "warning"].includes(message.type()))
      pageErrors.push(`${message.type()}: ${message.text()}`);
  });
  const state = await setupApiMocks(page);

  try {
    await gotoAppPage(
      page,
      baseUrl,
      "/novels",
      '[data-testid="create-novel-open"]',
    );
    await page.locator('[data-testid="create-novel-open"]').click();
    await page
      .locator('[data-testid="create-novel-title"]')
      .fill("Browser E2E Novel");
    await page.locator('[data-testid="create-novel-author"]').fill("Codex");
    await page
      .locator('[data-testid="create-novel-custom-genre"]')
      .fill("browser-e2e");
    await page.locator('[data-testid="create-novel-add-genre"]').click();
    await page.locator('[data-testid="create-novel-submit"]').click();

    await page
      .locator('[data-testid="novel-card"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await page.locator('[data-testid="novel-card"]').first().click();
    await waitForAppLocation(page, `/novels/${TEST_NOVEL_ID}`);
    await page
      .locator('[data-testid="novel-detail-title"]')
      .waitFor({ state: "visible", timeout: 10000 });

    const chapterCreatePromise = page.waitForResponse(
      (response) => response.url().endsWith("/api/chapters/"),
      { timeout: UI_TIMEOUT },
    );
    await page.locator('[data-testid="create-chapter"]').click();
    await chapterCreatePromise;
    assert(
      state.chapters.length === 1,
      "chapter was not created through the UI",
    );
    await waitForAppLocation(page, `/editor?novel_id=${TEST_NOVEL_ID}`);
    try {
      await page
        .locator('[data-testid="chapter-editor"]')
        .waitFor({ state: "visible", timeout: 10000 });
    } catch (error) {
      console.error("Editor page debug:", {
        url: page.url(),
        body: (await page.locator("body").innerText()).slice(0, 1000),
        editorCount: await page
          .locator('[data-testid="chapter-editor"]')
          .count(),
        editorPage: await page
          .locator(".editor-page")
          .evaluateAll((elements) =>
            elements.map((el) => el.outerHTML.slice(0, 2000)),
          ),
        html: (await page.locator("body").evaluate((el) => el.innerHTML)).slice(
          0,
          1500,
        ),
        errors: pageErrors.slice(-10),
        requests: state.requests.slice(-20),
      });
      throw error;
    }

    await page.locator('[data-testid="toggle-ai-panel"]').click();
    await page.locator('[data-testid="ai-generate-chapter"]').click();
    await page
      .locator('[data-testid="append-ai-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await page.locator('[data-testid="append-ai-result"]').click();

    await page.locator('[data-testid="chapter-editor"]').fill(REVISION_CONTENT);
    await page.locator('[data-testid="save-chapter"]').click();
    await delay(300);

    assert(state.saveCount >= 1, "chapter save was not called");
    assert(
      state.chapters[0]?.content === REVISION_CONTENT,
      "saved chapter content did not include revision",
    );

    await page.locator('[data-testid="ai-self-check-chapter"]').click();
    await delay(300);
    assert(
      state.selfCheckRequests.length === 1,
      "chapter self-check was not requested through the UI",
    );
    await page
      .locator(".ai-tabs")
      .getByRole("button", { name: "质量", exact: true })
      .click();
    await page.locator('[data-testid="quality-recheck"]').click();
    await delay(300);
    assert(
      state.qualityRecheckRequests.length === 1,
      "explicit quality recheck was not requested through the UI",
    );
    assert(
      state.qualityRecheckRequests[0]?.confirm_llm === true,
      "quality recheck did not include explicit confirmation",
    );
    await page.locator('[data-testid="quality-request-revision"]').click();
    await delay(300);
    assert(
      state.revisionDraftRequests.length >= 1,
      "quality issue revision draft was not requested through the UI",
    );
    assert(
      state.selfCheckRequests[0]?.novel_id === TEST_NOVEL_ID,
      "self-check request did not include novel_id",
    );
    assert(
      state.selfCheckRequests[0]?.chapter_id === TEST_CHAPTER_ID,
      "self-check request did not include chapter_id",
    );
    assert(
      state.selfCheckRequests[0]?.auto_save === true,
      "self-check request did not request auto_save",
    );

    await gotoAppPage(
      page,
      baseUrl,
      `/novels/${TEST_NOVEL_ID}`,
      '[data-testid="export-txt"]',
    );
    await page
      .locator('[aria-label="生成任务中心"]')
      .waitFor({ state: "visible", timeout: 10000 });
    const taskCenterText = await page
      .locator('[aria-label="生成任务中心"]')
      .innerText();
    assert(
      taskCenterText.includes("修订批次"),
      "unified task center did not display revision batch snapshots",
    );
    assert(
      taskCenterText.includes("任务监控摘要"),
      "task center did not display the monitoring summary",
    );
    assert(
      taskCenterText.includes("错误事件"),
      "task monitoring summary did not display error event counts",
    );
    assert(
      taskCenterText.includes("任务事件时间线"),
      "unified task center did not display the task event timeline",
    );
    assert(
      taskCenterText.includes("章节修订失败"),
      "task event timeline did not display revision item failures",
    );
    assert(
      taskCenterText.includes("查看更多事件"),
      "task event timeline did not display pagination controls",
    );
    const finishedTaskToggle = page.locator(
      '[data-testid="toggle-finished-tasks"]',
    );
    if ((await finishedTaskToggle.count()) > 0) {
      await finishedTaskToggle.click();
    }
    await page
      .locator('[aria-label="生成任务中心"]')
      .getByRole("button", { name: "查看任务详情" })
      .nth(1)
      .click();
    await page
      .locator('[data-testid="task-detail-panel"]')
      .waitFor({ state: "visible", timeout: 10000 });
    const taskDetailText = await page
      .locator('[data-testid="task-detail-panel"]')
      .innerText();
    assert(
      taskDetailText.includes("Browser E2E Chapter 2"),
      "task detail did not display revision batch failed item",
    );
    await screenshotAndAssert(
      page.locator('[aria-label="生成任务中心"]'),
      TASK_CENTER_SCREENSHOT,
    );
    await page
      .locator('[data-testid="self-check-plan"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await screenshotAndAssert(page, SELF_CHECK_PLAN_SCREENSHOT, {
      fullPage: true,
    });
    await page
      .locator('[data-testid="self-check-action-run_missing_self_checks"]')
      .click();
    await page
      .locator('[data-testid="self-check-queue"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await page.locator('[data-testid="self-check-queue-execute"]').click();
    await page
      .locator('[data-testid="self-check-queue-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.selfCheckBatchExecutions.length === 1,
      "self-check batch execution was not requested through the UI",
    );
    assert(
      state.selfCheckBatchExecutions[0]?.confirm_llm === true,
      "self-check batch did not include confirmation",
    );
    await screenshotAndAssert(page, SELF_CHECK_PLAN_SCREENSHOT, {
      fullPage: true,
    });
    await page
      .locator('[data-testid="self-check-action-revise_low_score_chapters"]')
      .click();
    await page
      .locator('[data-testid="self-check-queue"]')
      .waitFor({ state: "visible", timeout: 10000 });
    const revisionDraftRequestsBefore = state.revisionDraftRequests.length;
    await page.locator('[data-testid="self-check-revision-draft"]').click();
    await page
      .locator('[data-testid="self-check-revision-draft-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.revisionDraftRequests.length === revisionDraftRequestsBefore + 1,
      "revision draft was not requested through the UI",
    );
    assert(
      state.revisionDraftRequests.at(-1)?.confirm_llm === true,
      "revision draft did not include confirmation",
    );
    await page.locator('[data-testid="self-check-revision-apply"]').click();
    await page
      .locator('[data-testid="self-check-revision-apply-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.revisionApplyRequests.length === 1,
      "revision draft apply was not requested through the UI",
    );
    assert(
      state.revisionApplyRequests[0]?.confirm_apply === true,
      "revision draft apply did not include confirmation",
    );
    assert(
      state.revisionApplyRequests[0]?.confirm_llm === true,
      "revision draft apply did not confirm self-check LLM",
    );
    assert(
      state.chapters[0]?.content ===
        state.revisionApplyRequests[0]?.draft_content,
      "revision draft was not applied to chapter content",
    );
    await page.locator('[data-testid="self-check-revision-rollback"]').click();
    await page
      .locator('[data-testid="self-check-revision-rollback-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.revisionRollbackRequests.length === 1,
      "revision rollback was not requested through the UI",
    );
    assert(
      state.revisionRollbackRequests[0]?.confirm_rollback === true,
      "revision rollback did not include confirmation",
    );
    assert(
      state.chapters[0]?.content === REVISION_CONTENT,
      "revision rollback did not restore previous chapter content",
    );
    await page.locator('[data-testid="self-check-revision-batch"]').click();
    await page
      .locator('[data-testid="self-check-revision-batch-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.revisionBatchRequests.length === 1,
      "revision batch was not requested through the UI",
    );
    assert(
      state.revisionBatchRequests[0]?.confirm_llm === true,
      "revision batch did not include confirmation",
    );
    assert(
      state.revisionBatchRequests[0]?.max_llm_calls === 4,
      "revision batch did not include bounded max_llm_calls",
    );
    await delay(1500);
    assert(
      state.revisionBatchStatusRequests.length >= 1,
      "revision batch status was not polled through the UI",
    );
    await page
      .locator('[data-testid="self-check-revision-batch-retry"]')
      .click();
    await delay(1500);
    assert(
      state.revisionBatchRetryRequests.length === 1,
      "revision batch failed-item retry was not requested through the UI",
    );
    await page
      .locator('[data-testid="revision-diff-viewer"]')
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await page.locator('[data-testid="revision-history-toggle"]').click();
    await page
      .locator('[data-testid="revision-history-drawer"]')
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await page.locator('[data-testid="revision-history-undo-1"]').click();
    await delay(300);
    assert(
      state.revisionBatchUndoItemRequests.length === 1,
      "single-chapter revision undo was not requested through the UI",
    );
    assert(
      state.revisionBatchUndoItemRequests[0]?.confirm_undo === true,
      "single-chapter undo did not include confirmation",
    );
    await page.locator('[data-testid="revision-history-undo-batch"]').click();
    await delay(300);
    assert(
      state.revisionBatchUndoRequests.length === 1,
      "batch revision undo was not requested through the UI",
    );
    assert(
      state.revisionBatchUndoRequests[0]?.confirm_undo === true,
      "batch undo did not include confirmation",
    );
    await page
      .locator('[data-testid="self-check-revision-batch-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await page.locator('[data-testid="self-check-revision-batch"]').click();
    await page
      .locator('[data-testid="self-check-revision-batch-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    await page
      .locator('[data-testid="self-check-revision-batch-cancel"]')
      .click();
    assert(
      state.revisionBatchCancelRequests.length === 1,
      "revision batch cancel was not requested through the UI",
    );
    assert(
      state.revisionBatchCancelRequests[0]?.confirm_cancel === true,
      "revision batch cancel did not include confirmation",
    );
    await screenshotAndAssert(page, SELF_CHECK_PLAN_SCREENSHOT, {
      fullPage: true,
    });
    await page.locator('[data-testid="self-check-queue-open-first"]').click();
    await waitForAppLocation(
      page,
      `/editor?novel_id=${TEST_NOVEL_ID}&chapter_id=${TEST_CHAPTER_ID}`,
    );
    await gotoAppPage(
      page,
      baseUrl,
      `/novels/${TEST_NOVEL_ID}`,
      '[data-testid="export-txt"]',
    );
    await page
      .locator('[data-testid="self-check-revision-batch-result"]')
      .waitFor({ state: "visible", timeout: 10000 });
    const statusRequestsBeforeResume = state.revisionBatchStatusRequests.length;
    await page
      .locator('[data-testid="self-check-revision-batch-resume"]')
      .click();
    assert(
      state.revisionBatchResumeRequests.length === 1,
      "revision batch resume was not requested through the UI",
    );
    assert(
      state.revisionBatchResumeRequests[0]?.confirm_resume === true,
      "revision batch resume did not include confirmation",
    );
    await delay(1500);
    assert(
      state.revisionBatchStatusRequests.length > statusRequestsBeforeResume,
      "resumed revision batch status was not polled through the UI",
    );

    await gotoAppPage(
      page,
      baseUrl,
      `/characters?novel_id=${TEST_NOVEL_ID}`,
      '[data-testid="characters-page"]',
    );
    await page
      .locator('[data-testid="character-card"]')
      .first()
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await page
      .locator('[data-testid="character-status-card"]')
      .first()
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await expectCount(
      page.locator('[data-testid="character-card"]'),
      3,
      "characters page did not render mocked character cards",
    );
    await expectCount(
      page.locator('[data-testid="character-status-card"]'),
      3,
      "characters page did not render dynamic status cards",
    );

    const issuePanel = page.locator('[data-testid="character-issues-panel"]');
    await issuePanel.locator('[data-testid="character-issues-scan"]').click();
    await issuePanel
      .locator('[data-testid="character-issue-chapter"].has-critical')
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await expectCount(
      issuePanel.locator('[data-testid="character-issue-chapter"]'),
      2,
      "character issue scan did not render issue chapters",
    );

    const criticalIssueChapter = issuePanel.locator(
      '[data-testid="character-issue-chapter"].has-critical',
    );
    await criticalIssueChapter
      .locator('[data-testid="character-issue-chapter-toggle"]')
      .click();
    const criticalIssueItem = criticalIssueChapter.locator(
      '[data-testid="character-issue-item"].severity-critical',
    );
    await criticalIssueItem.waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await screenshotAndAssert(page, CHARACTERS_SCREENSHOT, { fullPage: true });
    const charactersText = await page
      .locator('[data-testid="characters-page"]')
      .innerText();
    assertNoSensitiveText(charactersText, "characters page");

    await criticalIssueItem
      .locator('[data-testid="character-issue-draft"]')
      .click();
    const draftModal = page.locator('.modal-content[role="dialog"]');
    await draftModal.waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await draftModal
      .locator('[data-testid="character-issue-draft-content"]')
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    await screenshotAndAssert(draftModal, CHARACTER_DRAFT_SCREENSHOT);
    const draftText = await draftModal.innerText();
    assertNoSensitiveText(draftText, "character issue draft modal");
    assert(
      state.characterIssueDraftRequests.length === 1,
      "character issue draft was not requested through the UI",
    );
    assert(
      state.characterIssueDraftRequests[0]?.confirm_llm === true,
      "character issue draft did not include LLM confirmation",
    );

    await draftModal.locator('[data-testid="character-issue-apply"]').click();
    await draftModal
      .locator(".apply-result.success")
      .waitFor({ state: "visible", timeout: UI_TIMEOUT });
    assert(
      state.characterIssueApplyRequests.length === 1,
      "character issue draft apply was not requested through the UI",
    );
    assert(
      state.characterIssueApplyRequests[0]?.confirm_apply === true,
      "character issue draft apply did not include confirmation",
    );
    await draftModal
      .locator('[data-testid="character-issue-rollback"]')
      .click();
    await draftModal
      .locator('[data-testid="character-issue-rollback"]')
      .waitFor({ state: "detached", timeout: UI_TIMEOUT });
    assert(
      state.characterIssueRollbackRequests.length === 1,
      "character issue revision rollback was not requested through the UI",
    );
    assert(
      state.characterIssueRollbackRequests[0]?.confirm_rollback === true,
      "character issue rollback did not include confirmation",
    );

    await gotoAppPage(
      page,
      baseUrl,
      `/novels/${TEST_NOVEL_ID}`,
      '[data-testid="export-txt"]',
    );
    await page.locator('[data-testid="readiness-calibration-toggle"]').click();
    await page.locator('[data-testid="calibration-tags"]').fill("browser-e2e");
    await page
      .locator('[data-testid="calibration-notes"]')
      .fill("metadata-only calibration");
    await page.locator('[data-testid="calibration-submit"]').click();
    await page
      .locator('[data-testid="calibration-saved"]')
      .waitFor({ state: "visible", timeout: 10000 });
    assert(
      state.calibrationRecords.length === 1,
      "publish calibration record was not saved",
    );
    const downloadPromise = page.waitForEvent("download", { timeout: 10000 });
    await page.locator('[data-testid="export-txt"]').click();
    const download = await downloadPromise;
    assert(
      download.suggestedFilename().endsWith(".txt"),
      "TXT export did not trigger a txt download",
    );
    assert(
      state.exportFormats.includes("txt"),
      "TXT export endpoint was not called",
    );

    console.log("Browser E2E check passed:");
    console.log("- Created a novel through the UI");
    console.log("- Created and opened a chapter");
    console.log("- Generated mock AI content without real LLM calls");
    console.log("- Saved a manual revision");
    console.log("- Ran and auto-saved a mocked chapter self-check");
    console.log("- Saved a metadata-only publish calibration record");
    console.log("- Exported TXT through the browser download flow");
    console.log("- Displayed chapter self-check remediation plan");
    console.log(
      "- Executed a mocked missing self-check queue from the browser",
    );
    console.log(
      "- Generated a mocked low-score chapter revision draft without saving",
    );
    console.log(
      "- Applied a mocked revision draft, reran self-check, and rolled it back",
    );
    console.log(
      "- Ran explicit quality recheck and opened a quality revision draft",
    );
    console.log(
      "- Displayed revision Diff and exercised single-chapter and batch undo",
    );
    console.log(
      "- Executed a mocked low-score revision batch and rolled back one item",
    );
    console.log(
      "- Restored a stale low-score revision batch from the self-check plan",
    );
    console.log(
      "- Displayed unified task snapshots for generation and low-score revision batches",
    );
    console.log("- Displayed the task monitoring summary in the task center");
    console.log(
      "- Displayed the unified task event timeline in the task center",
    );
    console.log(
      "- Expanded metadata-only task-center detail for a failed revision batch item",
    );
    console.log(
      "- Previewed and opened an actionable low-score self-check queue target",
    );
    console.log(
      "- Displayed mocked character cards, dynamic status cards, and issue remediation draft",
    );
    console.log(
      "- Applied and rolled back a mocked character consistency revision",
    );
    console.log(`- Screenshot: ${ACTION_PANEL_SCREENSHOT}`);
    console.log(`- Screenshot: ${SELF_CHECK_PLAN_SCREENSHOT}`);
    console.log(`- Screenshot: ${TASK_CENTER_SCREENSHOT}`);
    console.log(`- Screenshot: ${CHARACTERS_SCREENSHOT}`);
    console.log(`- Screenshot: ${CHARACTER_DRAFT_SCREENSHOT}`);
  } finally {
    await context.close();
    await browser.close();
  }
}

async function main() {
  const port = await findOpenPort();
  const baseUrl = `http://${HOST}:${port}`;
  const server = startViteServer(port);
  try {
    await waitForHttp(baseUrl);
    await runBrowserFlow(baseUrl);
  } catch (error) {
    console.error(`Browser E2E check failed: ${error.message}`);
    if (server.output.length) {
      console.error("\nVite output:");
      console.error(server.output.join("").slice(-4000));
    }
    process.exitCode = 1;
  } finally {
    await server.stop();
  }
}

await main();
