import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountVectorDiagnosticsAfterLoad,
  resetVectorDiagnosticsMocks,
} from "./vector-diagnostics-panel-test-utils";

describe("VectorDiagnosticsPanel", () => {
  beforeEach(() => {
    resetVectorDiagnosticsMocks();
  });

  it("首次加载显示轻量诊断 (check_model=false)", async () => {
    const wrapper = await mountVectorDiagnosticsAfterLoad();

    expect(axios.get).toHaveBeenCalledWith("/references/vector-diagnostics", {
      params: { check_model: false },
    });
    expect(wrapper.text()).toContain("语义检索诊断");
    expect(wrapper.text()).toContain("1,500");
  });

  it("状态指标显示关键词降级状态", async () => {
    const wrapper = await mountVectorDiagnosticsAfterLoad({
      readiness: "ready",
      degraded_to_keyword: false,
    });

    expect(wrapper.text()).toContain("关键词降级");
    expect(wrapper.text()).toContain("否");
  });
});
