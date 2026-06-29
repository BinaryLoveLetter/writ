import { describe, expect, it } from "vitest";
import { checkpointsFromResponse } from "../utils/taskCenter";

describe("taskCenter checkpoint direct response utils", () => {
  it("derives checkpoint collections from flat array responses", () => {
    const checkpoint = { task_id: "task-1", chapter_id: "chapter-1" };

    expect(checkpointsFromResponse([checkpoint])).toEqual([checkpoint]);
  });
});
