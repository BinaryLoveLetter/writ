import { describe, it, expect, beforeEach } from "vitest";
import {
  mountVectorDiagnosticsAfterLoad,
  resetVectorDiagnosticsMocks,
} from "./vector-diagnostics-panel-test-utils";

describe("VectorDiagnosticsPanel model check state", () => {
  beforeEach(() => {
    resetVectorDiagnosticsMocks();
  });

  it("显示运行时模型检查状态", async () => {
    const wrapper = await mountVectorDiagnosticsAfterLoad({
      runtime: { model_checked: true, semantic_search_ready: false },
    });

    expect(wrapper.text()).toContain("运行时模型检查");
  });

  it("未执行模型检查时显示未执行", async () => {
    const wrapper = await mountVectorDiagnosticsAfterLoad({
      runtime: { model_checked: false, semantic_search_ready: false },
    });

    expect(wrapper.text()).toContain("未执行");
  });
});
