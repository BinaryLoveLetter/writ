import { describe, expect, it } from "vitest";
import { resultMessage } from "../utils/referenceMaintenance";

describe("referenceMaintenance result message utils", () => {
  it("reads generic result messages with fallback", () => {
    expect(resultMessage({ message: "迁移完成" }, "默认完成")).toBe("迁移完成");
    expect(resultMessage({}, "默认完成")).toBe("默认完成");
  });
});
