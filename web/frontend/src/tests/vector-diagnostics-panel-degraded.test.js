import { describe, it, expect, beforeEach } from "vitest";
import {
  mountVectorDiagnosticsAfterLoad,
  resetVectorDiagnosticsMocks,
} from "./vector-diagnostics-panel-test-utils";

describe("VectorDiagnosticsPanel degraded state", () => {
  beforeEach(() => {
    resetVectorDiagnosticsMocks();
  });

  it("降级状态显示修复建议和关键词降级徽标", async () => {
    const wrapper = await mountVectorDiagnosticsAfterLoad({
      readiness: "degraded",
      degraded_to_keyword: true,
      degrade_reason: "模型未加载",
      fix_suggestions: [
        {
          severity: "error",
          title: "模型加载失败",
          detail: "无法加载 BGE-M3 模型",
          fix: "pip install sentence-transformers",
        },
      ],
    });

    expect(wrapper.text()).toContain("降级");
    expect(wrapper.text()).toContain("当前使用关键词搜索");
    expect(wrapper.text()).toContain("降级原因");
    expect(wrapper.text()).toContain("模型未加载");
    expect(wrapper.text()).toContain("模型加载失败");
    expect(wrapper.text()).toContain("pip install sentence-transformers");
  });
});
