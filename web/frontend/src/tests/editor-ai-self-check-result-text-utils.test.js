import { describe, expect, it } from "vitest";
import { selfCheckResultText } from "../utils/editorAiActions";

describe("editor AI self-check result text utils", () => {
  it("formats self-check result text", () => {
    expect(
      selfCheckResultText({
        verdict: "PARTIAL",
        overall_rating: "B",
        check_result: "需要补足伏笔回收。",
      }),
    ).toBe(
      "🩺 章节自检结果\n综合判定：⚠️ 部分通过\n评分：B\n\n需要补足伏笔回收。",
    );
  });
});
