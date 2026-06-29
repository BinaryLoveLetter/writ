import { describe, it, expect } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  queueGeneratorGetResponse,
  queueGeneratorPostResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator checkpoint resume flow", () => {
  setupGeneratorTestHarness();

  it("fetches checkpoints and resumes from a checkpoint task", async () => {
    queueGeneratorGetResponse([
      {
        task_id: "task-old",
        novel_id: "novel-1",
        completed_chapters: 3,
        total_chapters: 5,
      },
    ]);
    queueGeneratorPostResponse({
      task_id: "task-old",
      resumed_from_chapter: 4,
      message: "已从第4章恢复生成任务",
    });

    const generator = createGenerator();

    await generator.fetchCheckpoints();
    const result = await generator.resumeFromCheckpoint("task-old");

    const axios = getGeneratorAxios();
    expect(axios.get).toHaveBeenCalledWith("/generator/checkpoints");
    expect(axios.post).toHaveBeenCalledWith("/generator/resume/task-old");
    expect(generator.checkpoints.value[0].novel_id).toBe("novel-1");
    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
    expect(result.resumed_from_chapter).toBe(4);
  });
});
