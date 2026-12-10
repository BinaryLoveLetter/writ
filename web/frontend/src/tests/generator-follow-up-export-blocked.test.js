import { describe, it, expect } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  getGeneratorToast,
  queueGeneratorGetResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator export follow-up gate", () => {
  setupGeneratorTestHarness();

  it("blocks export follow-up downloads when publish gate fails", async () => {
    queueGeneratorGetResponse({
      ready: false,
      export: null,
      readiness: {
        passed: false,
        summary: {
          blockers: 1,
          warnings: 2,
        },
      },
    });

    const generator = createGenerator();
    const result = await generator.runPipelineAction({
      action: "export",
      method: "GET",
      target: "/api/novels/novel-1/publish-export?format=txt",
      description: "导出 TXT",
    });

    const axios = getGeneratorAxios();
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/publish-export?format=txt",
    );
    expect(globalThis.URL.createObjectURL).not.toHaveBeenCalled();
    expect(HTMLAnchorElement.prototype.click).not.toHaveBeenCalled();
    expect(result.ready).toBe(false);
    expect(
      generator.logs.value.some((log) => log.message.includes("已阻止导出")),
    ).toBe(true);
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "发布检查未通过，未导出半成品：1 阻断 / 2 警告",
      "warning",
      6000,
    );
  });
});
