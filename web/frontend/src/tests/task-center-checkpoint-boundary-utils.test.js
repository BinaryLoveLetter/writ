import { describe, expect, it } from "vitest";
import { checkpointsFromResponse } from "../utils/taskCenter";

describe("taskCenter checkpoint boundary utils", () => {
  it("falls back to an empty collection for non-array response data", () => {
    const checkpoint = { task_id: "task-1", chapter_id: "chapter-1" };

    expect(checkpointsFromResponse({ data: { items: [checkpoint] } })).toEqual(
      [],
    );
  });
});
