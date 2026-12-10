import { describe, expect, it } from "vitest";
import {
  isRunningGenerationStatus,
  normalizedGenerationProgress,
} from "../utils/generatorProgress";

describe("generatorProgress utils", () => {
  it("detects statuses that should keep generation controls active", () => {
    expect(isRunningGenerationStatus("paused")).toBe(true);
    expect(isRunningGenerationStatus("running")).toBe(true);
    expect(isRunningGenerationStatus("pending")).toBe(true);
  });

  it("normalizes generation progress without losing zero values", () => {
    expect(
      normalizedGenerationProgress(
        {
          task_id: "",
          progress_percent: 0,
          completed_chapters: 0,
          failed_chapters: 0,
          estimated_time_remaining: 0,
        },
        {
          task_id: "task-1",
          progress_percent: 50,
          completed_chapters: 3,
          failed_chapters: 1,
          estimated_time_remaining: 120,
        },
      ),
    ).toEqual({
      task_id: "task-1",
      progress_percent: 0,
      completed_chapters: 0,
      failed_chapters: 0,
      estimated_time_remaining: 0,
    });
  });
});
