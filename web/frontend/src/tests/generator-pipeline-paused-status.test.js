import { describe, it, expect, vi } from "vitest";
import {
  createGenerator,
  queueGeneratorGetResponse,
  queueGeneratorPostResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator paused pipeline status", () => {
  setupGeneratorTestHarness();

  it("syncs paused state from pipeline generation progress", async () => {
    queueGeneratorPostResponse({
      pipeline_id: "pipeline-2",
      novel_id: "novel-1",
    });
    queueGeneratorGetResponse({
      pipeline_id: "pipeline-2",
      status: "generating",
      novel_id: "novel-1",
      steps: [],
      error: null,
      generation_progress: {
        task_id: "task-2",
        status: "paused",
        progress_percent: 25,
        completed_chapters: 1,
        failed_chapters: 0,
        estimated_time_remaining: 300,
      },
      next_actions: [],
    });
    queueGeneratorGetResponse({
      pipeline_id: "pipeline-2",
      status: "generating",
      novel_id: "novel-1",
      steps: [],
      error: null,
      generation_progress: {
        task_id: "task-2",
        status: "running",
        progress_percent: 30,
        completed_chapters: 1,
        failed_chapters: 0,
        estimated_time_remaining: 260,
      },
      next_actions: [],
    });

    const generator = createGenerator();

    await generator.oneClickGenerate({ title: "测试小说" });
    await vi.advanceTimersByTimeAsync(3000);

    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(true);

    await vi.advanceTimersByTimeAsync(3000);

    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
  });
});
