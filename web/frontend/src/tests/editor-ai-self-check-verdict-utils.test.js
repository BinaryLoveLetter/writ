import { describe, expect, it } from "vitest";
import { verdictText } from "../utils/editorAiActions";

describe("editor AI self-check verdict utils", () => {
  it("formats self-check verdict labels", () => {
    expect(verdictText("PASS")).toBe("✅ 通过");
    expect(verdictText("PARTIAL")).toBe("⚠️ 部分通过");
    expect(verdictText("FAIL")).toBe("❌ 未通过");
  });
});
