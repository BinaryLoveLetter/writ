import { describe, expect, it } from "vitest";
import { checkpointsFromResponse } from "../utils/taskCenter";

describe("taskCenter checkpoint response utils", () => {
  it("derives checkpoint collections from nested responses", () => {
    const checkpoint = { task_id: "task-1", chapter_id: "chapter-1" };

    expect(checkpointsFromResponse({ data: [checkpoint] })).toEqual([
      checkpoint,
    ]);
  });
});
