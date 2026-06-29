import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountVectorDiagnosticsPanel,
  resetVectorDiagnosticsMocks,
} from "./vector-diagnostics-panel-test-utils";

describe("VectorDiagnosticsPanel states", () => {
  beforeEach(() => {
    resetVectorDiagnosticsMocks();
  });

  it("错误状态不泄露敏感信息", async () => {
    axios.get.mockRejectedValueOnce({
      response: {
        data: { detail: "服务不可用" },
      },
    });

    const wrapper = await mountVectorDiagnosticsPanel();

    const errorText = wrapper.text();
    expect(errorText).toContain("加载诊断失败");
    expect(errorText).toContain("服务不可用");
    expect(errorText).not.toContain("api_key");
    expect(errorText).not.toContain("password");
    expect(errorText).not.toContain("secret");
  });

  it("不在错误消息中暴露本地文件路径", async () => {
    axios.get.mockRejectedValueOnce(new Error("Network Error"));

    const wrapper = await mountVectorDiagnosticsPanel();

    const errorText = wrapper.text();
    expect(errorText).not.toContain("C:\\");
    expect(errorText).not.toContain("/home/");
    expect(errorText).not.toContain("Users");
  });
});
