import { describe, it, expect } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  queueGeneratorGetResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator self-check queue follow-up actions", () => {
  setupGeneratorTestHarness();

  it("previews post-generation self-check queue follow-up actions", async () => {
    queueGeneratorGetResponse({
      dry_run: true,
      content_included: false,
      summary: {
        total_items: 2,
        estimated_total_llm_calls: 2,
      },
      items: [
        { chapter_number: 1, status: "missing" },
        { chapter_number: 2, status: "invalid" },
      ],
    });

    const generator = createGenerator();
    const result = await generator.runPipelineAction({
      action: "self_check_queue",
      method: "GET",
      target: "/api/chapters/self-check-queue/novel-1?action_type=all&limit=20",
      description: "Preview self-check queue",
    });

    const axios = getGeneratorAxios();
    expect(axios.get).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1?action_type=all&limit=20",
    );
    expect(result.dry_run).toBe(true);
    expect(result.content_included).toBe(false);
    expect(generator.pipelineActionResult.value.action).toBe(
      "self_check_queue",
    );
    expect(
      generator.logs.value.some((log) =>
        log.message.includes("自检队列预览完成"),
      ),
    ).toBe(true);
  });
});
