import { describe, expect, it } from "vitest";
import { savedStatusLabel } from "../utils/productWorkspaceView";

describe("productWorkspaceView saved status labels", () => {
  it("maps saved status labels", () => {
    expect(savedStatusLabel(true)).toBe("已存");
    expect(savedStatusLabel(false)).toBe("未存");
    expect(savedStatusLabel(undefined)).toBe("未存");
  });
});
