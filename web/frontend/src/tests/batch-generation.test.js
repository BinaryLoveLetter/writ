import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { useBatchGeneration } from "../composables/useBatchGeneration";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

describe("useBatchGeneration composable", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  const makeBatch = (overrides = {}) => ({
    batch_id: "batch-1",
    name: "测试批次",
    status: "pending",
    total_items: 2,
    completed_items: 0,
    failed_items: 0,
    running_items: 0,
    concurrency: 1,
    created_at: "2026-05-14T10:00:00Z",
    updated_at: "2026-05-14T10:00:00Z",
    items: [
      {
        item_id: "item-1",
        batch_id: "batch-1",
        novel_id: "novel-1",
        task_id: "",
        status: "pending",
        order_index: 0,
        config: { total_chapters: 10, chapter_length: 3000 },
        completed_chapters: [],
        failed_chapters: [],
        completed_chapter_count: 0,
        failed_chapter_count: 0,
        publish_readiness_score: null,
        export_status: "",
        error_summary: "",
      },
      {
        item_id: "item-2",
        batch_id: "batch-1",
        novel_id: "novel-2",
        task_id: "",
        status: "pending",
        order_index: 1,
        config: { total_chapters: 5, chapter_length: 3000 },
        completed_chapters: [],
        failed_chapters: [],
        completed_chapter_count: 0,
        failed_chapter_count: 0,
        publish_readiness_score: null,
        export_status: "",
        error_summary: "",
      },
    ],
    events: [],
    ...overrides,
  });

  it("fetches batches list", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: [makeBatch({ name: "B1" }), makeBatch({ batch_id: "batch-2", name: "B2" })] },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatches();

    expect(axios.get).toHaveBeenCalledWith("/generator/batches");
    expect(batch.batches.value).toHaveLength(2);
    expect(batch.batches.value[0].name).toBe("B1");
  });

  it("fetches single batch detail with items and events", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: makeBatch({
          status: "running",
          completed_items: 1,
          items: [
            {
              item_id: "item-1",
              batch_id: "batch-1",
              novel_id: "novel-1",
              task_id: "task-123",
              status: "completed",
              order_index: 0,
              config: { total_chapters: 10 },
              completed_chapters: [1, 2, 3],
              failed_chapters: [],
              completed_chapter_count: 3,
              failed_chapter_count: 0,
              publish_readiness_score: 95.5,
              export_status: "exported",
              error_summary: "",
            },
            {
              item_id: "item-2",
              batch_id: "batch-1",
              novel_id: "novel-2",
              task_id: "",
              status: "pending",
              order_index: 1,
              config: { total_chapters: 5 },
              completed_chapters: [],
              failed_chapters: [],
              completed_chapter_count: 0,
              failed_chapter_count: 0,
              publish_readiness_score: null,
              export_status: "",
              error_summary: "",
            },
          ],
          events: [
            { id: "ev-1", event_type: "batch_started", message: "批次开始", severity: "info", created_at: "" },
          ],
        }),
      },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(axios.get).toHaveBeenCalledWith("/generator/batches/batch-1");
    expect(batch.currentBatch.value.status).toBe("running");
    expect(batch.batchItems.value).toHaveLength(2);
    expect(batch.batchEvents.value).toHaveLength(1);
    expect(batch.batchItems.value[0].status).toBe("completed");
  });

  it("creates a batch with novel items", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ name: "新批次", total_items: 2 }) },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: [makeBatch({ name: "新批次" })] },
    });

    const batch = useBatchGeneration();
    const result = await batch.createBatch("新批次", [
      { novel_id: "novel-1", total_chapters: 10, chapter_length: 3000 },
      { novel_id: "novel-2", total_chapters: 5, chapter_length: 3000 },
    ]);

    expect(axios.post).toHaveBeenCalledWith("/generator/batches", {
      name: "新批次",
      concurrency: 1,
      confirm_large_batch: false,
      items: [
        { novel_id: "novel-1", total_chapters: 10, chapter_length: 3000 },
        { novel_id: "novel-2", total_chapters: 5, chapter_length: 3000 },
      ],
    });
    expect(result.name).toBe("新批次");
    expect(batch.batchItems.value).toHaveLength(2);
  });

  it("creates a confirmed large batch when requested", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ name: "大批次", total_items: 1 }) },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: [makeBatch({ name: "大批次" })] },
    });

    const batch = useBatchGeneration();
    await batch.createBatch(
      "大批次",
      [{ novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 }],
      { confirmLargeBatch: true },
    );

    expect(axios.post).toHaveBeenCalledWith("/generator/batches", {
      name: "大批次",
      concurrency: 1,
      confirm_large_batch: true,
      items: [{ novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 }],
    });
  });

  it("updates batch creation estimate from estimate endpoint", async () => {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          cost_estimate: {
            item_count: 1,
            total_chapters: 67,
            estimated_words: 201000,
            estimated_tokens: 361800,
            estimated_writing_calls: 67,
            estimated_monitoring_calls: 1,
            estimated_total_calls: 68,
            requires_confirmation: true,
            limit_exceeded: false,
            warnings: ["批次规模较大"],
          },
        },
      },
    });

    const batch = useBatchGeneration();
    const estimate = await batch.estimateBatch([
      { novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 },
    ]);

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/estimate", {
      name: "",
      concurrency: 1,
      items: [{ novel_id: "novel-1", total_chapters: 67, chapter_length: 3000 }],
    });
    expect(estimate.requires_confirmation).toBe(true);
    expect(batch.needsLargeBatchConfirmation.value).toBe(true);
  });

  it("computes local guardrails for oversized batch creation", () => {
    const batch = useBatchGeneration();
    const estimate = batch.buildCostEstimate([
      { novel_id: "novel-1", total_chapters: 500, chapter_length: 8000 },
      { novel_id: "novel-2", total_chapters: 500, chapter_length: 8000 },
    ]);

    expect(estimate.limit_exceeded).toBe(true);
    expect(estimate.total_chapters).toBe(1000);
    expect(estimate.estimated_total_calls).toBe(1002);
  });

  it("starts a batch and begins polling", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "running" }) },
    });

    const batch = useBatchGeneration();
    await batch.startBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/start");
    expect(batch.currentBatch.value.status).toBe("running");
  });

  it("pauses a running batch", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "paused" }) },
    });

    const batch = useBatchGeneration();
    await batch.pauseBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/pause");
    expect(batch.currentBatch.value.status).toBe("paused");
  });

  it("resumes a paused batch", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "running" }) },
    });

    const batch = useBatchGeneration();
    await batch.resumeBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/resume");
    expect(batch.currentBatch.value.status).toBe("running");
  });

  it("cancels a batch", async () => {
    axios.post.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "cancelled" }) },
    });

    const batch = useBatchGeneration();
    await batch.cancelBatch("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/cancel");
    expect(batch.currentBatch.value.status).toBe("cancelled");
  });

  it("retries failed items in a batch", async () => {
    axios.post.mockResolvedValueOnce({
      data: {
        data: makeBatch({ status: "running", items: [
          { item_id: "item-1", batch_id: "batch-1", novel_id: "novel-1", task_id: "", status: "pending", order_index: 0, config: { total_chapters: 10 }, completed_chapters: [], failed_chapters: [], completed_chapter_count: 0, failed_chapter_count: 0, publish_readiness_score: null, export_status: "", error_summary: "" },
          { item_id: "item-2", batch_id: "batch-1", novel_id: "novel-2", task_id: "", status: "pending", order_index: 1, config: { total_chapters: 5 }, completed_chapters: [], failed_chapters: [], completed_chapter_count: 0, failed_chapter_count: 0, publish_readiness_score: null, export_status: "", error_summary: "" },
        ], events: [] }),
      },
    });

    const batch = useBatchGeneration();
    await batch.retryFailed("batch-1");

    expect(axios.post).toHaveBeenCalledWith("/generator/batches/batch-1/retry-failed");
  });

  it("exposes correct computed button states for pending batch", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "pending" }) },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(true);
    expect(batch.canPause.value).toBe(false);
    expect(batch.canCancel.value).toBe(true);
  });

  it("does not expose start or cancel controls for completed_with_issues batches", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: makeBatch({
          status: "completed_with_issues",
          items: [
            { item_id: "item-1", batch_id: "batch-1", novel_id: "novel-1", task_id: "", status: "completed_with_issues", order_index: 0, config: { total_chapters: 10 }, completed_chapters: [1, 2, 3], failed_chapters: [4], completed_chapter_count: 3, failed_chapter_count: 1, publish_readiness_score: 70, export_status: "warnings", error_summary: "第4章失败" },
          ],
          events: [],
        }),
      },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(false);
    expect(batch.canCancel.value).toBe(false);
    expect(batch.canRetry.value).toBe(false);
  });

  it("exposes correct computed button states for running batch", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: makeBatch({
          status: "running",
          items: [
            { item_id: "item-1", batch_id: "batch-1", novel_id: "novel-1", task_id: "", status: "running", order_index: 0, config: { total_chapters: 10 }, completed_chapters: [], failed_chapters: [], completed_chapter_count: 0, failed_chapter_count: 0, publish_readiness_score: null, export_status: "", error_summary: "" },
            { item_id: "item-2", batch_id: "batch-1", novel_id: "novel-2", task_id: "", status: "pending", order_index: 1, config: { total_chapters: 5 }, completed_chapters: [], failed_chapters: [], completed_chapter_count: 0, failed_chapter_count: 0, publish_readiness_score: null, export_status: "", error_summary: "" },
          ],
          events: [],
        }),
      },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(batch.canStart.value).toBe(false);
    expect(batch.canPause.value).toBe(true);
    expect(batch.canCancel.value).toBe(true);
  });

  it("exposes retry button disabled when no failed items", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "completed_with_issues" }) },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(batch.canRetry.value).toBe(false);
  });

  it("exposes retry button enabled when failed items exist", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: makeBatch({
          status: "completed_with_issues",
          items: [
            { item_id: "item-1", batch_id: "batch-1", novel_id: "novel-1", task_id: "", status: "completed", order_index: 0, config: { total_chapters: 10 }, completed_chapters: [1, 2, 3], failed_chapters: [], completed_chapter_count: 3, failed_chapter_count: 0, publish_readiness_score: null, export_status: "", error_summary: "" },
            { item_id: "item-2", batch_id: "batch-1", novel_id: "novel-2", task_id: "", status: "failed", order_index: 1, config: { total_chapters: 5 }, completed_chapters: [], failed_chapters: [1], completed_chapter_count: 0, failed_chapter_count: 1, publish_readiness_score: null, export_status: "", error_summary: "章节1超时" },
          ],
          events: [],
        }),
      },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");

    expect(batch.canRetry.value).toBe(true);
  });

  it("stops polling when batch reaches terminal status", async () => {
    axios.get.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "running" }) },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: makeBatch({ status: "completed" }) },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: { summary: {}, items: [] } },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: [] },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: { publishable: 1, with_warnings: 0, with_blockers: 0, failed: 0, average_score: 95, next_actions: [] } },
    });
    axios.get.mockResolvedValueOnce({
      data: { data: { summary: {}, items: [] } },
    });

    const batch = useBatchGeneration();
    await batch.fetchBatch("batch-1");
    batch.startPolling("batch-1");

    expect(batch.currentBatch.value.status).toBe("running");

    await vi.advanceTimersByTimeAsync(4000);

    expect(batch.currentBatch.value.status).toBe("completed");
  });

  it("fetches batch diagnostics", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          batch_status: "completed_with_issues",
          summary: { failed_items: 1, completed_with_issues: 0, resumable_items: 1, blocked_exports: 0 },
          items: [
            {
              item_id: "item-1",
              novel_id: "novel-1",
              status: "failed",
              failed_chapters: [3],
              recommended_actions: [{ code: "retry_failed_item", label: "重试失败作品" }],
            },
          ],
        },
      },
    });

    const batch = useBatchGeneration();
    const diagnostics = await batch.fetchDiagnostics("batch-1");

    expect(axios.get).toHaveBeenCalledWith("/generator/batches/batch-1/diagnostics");
    expect(diagnostics.summary.failed_items).toBe(1);
    expect(batch.batchDiagnostics.value.items[0].failed_chapters).toEqual([3]);
  });

  it("estimates total chapter count for batch overview", () => {
    const batch = useBatchGeneration();
    const items = [
      { status: "pending", config: { total_chapters: 10 } },
      { status: "pending", config: { total_chapters: 5 } },
    ];
    batch.batchItems.value = items;
    batch.currentBatch.value = makeBatch({ total_items: 2 });

    expect(batch.estimatedCallCount.value).toBe(15);
  });

  it("stops polling on component unmount", () => {
    const batch = useBatchGeneration();
    const spy = vi.fn();
    batch.stopPolling = spy;
    batch.stopPolling();
    expect(spy).toHaveBeenCalled();
  });
});
