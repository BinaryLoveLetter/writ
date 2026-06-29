import { describe, it, expect } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  getGeneratorToast,
  queueGeneratorGetResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator export follow-up actions", () => {
  setupGeneratorTestHarness();

  it("runs export follow-up actions and triggers a browser download", async () => {
    queueGeneratorGetResponse({
      ready: true,
      export: {
        content: "导出正文",
        format: "txt",
        filename: "测试小说.txt",
        mime_type: "text/plain",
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
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(HTMLAnchorElement.prototype.click).toHaveBeenCalled();
    expect(result).toEqual({
      ready: true,
      format: "txt",
      filename: "测试小说.txt",
      downloaded: true,
      characterCount: 4,
    });
    expect(
      generator.logs.value.some((log) =>
        log.message.includes("测试小说.txt，约 4 字符"),
      ),
    ).toBe(true);
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "已导出 TXT：测试小说.txt",
      "success",
      5000,
    );
  });
});
