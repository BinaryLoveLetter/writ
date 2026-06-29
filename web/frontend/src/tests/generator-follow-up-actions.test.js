import { describe, it, expect } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  queueGeneratorGetResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator follow-up actions", () => {
  setupGeneratorTestHarness();

  it("runs publish-readiness follow-up actions from normalized API targets", async () => {
    queueGeneratorGetResponse({
      passed: true,
      score: 93,
      summary: {
        blockers: 0,
        warnings: 1,
      },
    });

    const generator = createGenerator();
    const result = await generator.runPipelineAction({
      action: "publish_readiness",
      method: "GET",
      target: "/api/novels/novel-1/publish-readiness",
      description: "运行发布前硬性检查",
    });

    const axios = getGeneratorAxios();
    expect(axios.get).toHaveBeenCalledWith("/novels/novel-1/publish-readiness");
    expect(result.score).toBe(93);
    expect(generator.pipelineActionResult.value.action).toBe(
      "publish_readiness",
    );
    expect(
      generator.logs.value.some((log) => log.message.includes("发布检查通过")),
    ).toBe(true);
  });
});
