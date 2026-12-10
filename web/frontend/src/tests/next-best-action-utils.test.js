import { describe, expect, it } from "vitest";
import { nextActionPriorityText } from "../utils/nextBestActionView";

describe("nextBestActionView", () => {
  it("maps next action priority labels with fallback", () => {
    expect(nextActionPriorityText("high")).toBe("优先");
    expect(nextActionPriorityText("medium")).toBe("建议");
    expect(nextActionPriorityText("low")).toBe("可选");
    expect(nextActionPriorityText("custom")).toBe("建议");
  });
});
