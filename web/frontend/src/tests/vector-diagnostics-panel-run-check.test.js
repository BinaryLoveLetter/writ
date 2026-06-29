import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushVectorDiagnosticsPromises,
  mountVectorDiagnosticsPanel,
  queueVectorDiagnostics,
  resetVectorDiagnosticsMocks,
} from "./vector-diagnostics-panel-test-utils";

describe("VectorDiagnosticsPanel runtime check", () => {
  beforeEach(() => {
    resetVectorDiagnosticsMocks();
  });

  it("点击运行诊断调用 check_model=true", async () => {
    queueVectorDiagnostics();
    queueVectorDiagnostics({
      runtime: { model_checked: true, semantic_search_ready: true },
    });

    const wrapper = await mountVectorDiagnosticsPanel();

    await wrapper.find('[aria-label="运行时诊断"]').trigger("click");
    await flushVectorDiagnosticsPromises();

    const calls = axios.get.mock.calls;
    const checkModelCall = calls.find(
      (call) =>
        call[1] && call[1].params && call[1].params.check_model === true,
    );
    expect(checkModelCall).toBeTruthy();
  });
});
