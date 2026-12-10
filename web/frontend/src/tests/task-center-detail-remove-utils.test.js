import { describe, expect, it } from "vitest";
import { removeTaskDetail } from "../utils/taskCenter";

describe("taskCenter detail remove utils", () => {
  it("removes task details immutably", () => {
    const task = {
      task_type: "low_score_revision_batch",
      task_id: "batch id/1",
    };
    const initial = {
      "generation:other": { ok: true },
      "low_score_revision_batch:batch id/1": { content_included: false },
    };

    expect(removeTaskDetail(initial, task)).toEqual({
      "generation:other": { ok: true },
    });
    expect(initial).toEqual({
      "generation:other": { ok: true },
      "low_score_revision_batch:batch id/1": { content_included: false },
    });
  });
});
