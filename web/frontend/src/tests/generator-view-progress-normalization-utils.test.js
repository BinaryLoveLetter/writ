import { describe, expect, it } from "vitest";
import { normalizedGenerationProgress } from "../utils/generatorView";

describe("generatorView progress normalization utils", () => {
  it("re-exports generation progress normalization helper", () => {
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
