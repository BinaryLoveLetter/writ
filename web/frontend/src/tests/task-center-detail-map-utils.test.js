import { describe, expect, it } from "vitest";
import { withTaskDetail } from "../utils/taskCenter";

describe("taskCenter detail map utils", () => {
  it("adds task details immutably", () => {
    const task = {
      task_type: "low_score_revision_batch",
      task_id: "batch id/1",
    };
    const detail = { content_included: false };
    const initial = { "generation:other": { ok: true } };
    const withDetail = withTaskDetail(initial, task, detail);

    expect(withDetail).toEqual({
      "generation:other": { ok: true },
      "low_score_revision_batch:batch id/1": detail,
    });
    expect(initial).toEqual({ "generation:other": { ok: true } });
  });
});
