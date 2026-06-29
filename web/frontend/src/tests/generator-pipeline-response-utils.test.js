import { describe, expect, it } from "vitest";
import {
  checkpointList,
  pipelineStartData,
  resumeTaskData,
} from "../utils/generatorProgress";

describe("generator pipeline response utils", () => {
  it("normalizes pipeline start payloads", () => {
    expect(pipelineStartData({ data: { pipeline_id: "pipe-1" } })).toEqual({
      pipeline_id: "pipe-1",
    });
  });

  it("normalizes checkpoint lists", () => {
    expect(checkpointList({ data: [{ task_id: "old-task" }] })).toEqual([
      { task_id: "old-task" },
    ]);
  });

  it("normalizes resume task payloads", () => {
    expect(resumeTaskData({ data: { new_task_id: "task-2" } })).toEqual({
      new_task_id: "task-2",
    });
  });
});
