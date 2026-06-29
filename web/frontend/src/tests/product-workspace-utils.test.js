import { describe, expect, it } from "vitest";
import { formatWords } from "../utils/productWorkspaceView";

describe("productWorkspaceView", () => {
  it("formats word counts for workspace cards", () => {
    expect(formatWords(0)).toBe("0 字");
    expect(formatWords(1200)).toBe("1,200 字");
    expect(formatWords(12000)).toBe("1.2 万字");
  });
});
