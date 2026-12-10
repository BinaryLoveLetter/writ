import { describe, expect, it } from "vitest";
import {
  levelLabel,
  narrativeStatusLabel,
  operationsHealthLevelLabel,
  readinessStatusLabel,
  semanticStatusLabel,
} from "../utils/productWorkspaceView";

describe("productWorkspaceView operation labels", () => {
  it("maps operations summary labels", () => {
    expect(levelLabel("error")).toBe("异常");
    expect(levelLabel("ok")).toBe("稳定");
    expect(levelLabel("missing")).toBe("未知");

    expect(operationsHealthLevelLabel("error")).toBe("需要处理");
    expect(operationsHealthLevelLabel("active")).toBe("运行中");
    expect(operationsHealthLevelLabel("other")).toBe("未检查");

    expect(readinessStatusLabel("blocked")).toBe("阻断");
    expect(readinessStatusLabel("needs_review")).toBe("待审");
    expect(readinessStatusLabel("")).toBe("未检");

    expect(semanticStatusLabel("degraded")).toBe("降级");
    expect(semanticStatusLabel("not_checked")).toBe("未检");
    expect(semanticStatusLabel("other")).toBe("未知");

    expect(narrativeStatusLabel("preview_ready")).toBe("预览");
    expect(narrativeStatusLabel("not_selected")).toBe("未选");
    expect(narrativeStatusLabel("other")).toBe("未知");
  });
});
