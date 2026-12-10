import { describe, expect, it } from "vitest";
import {
  consistencyIssues,
  consistencyQuality,
  continuationSuggestion,
  generatedChapterContent,
  summaryText,
} from "../utils/editorAiActions";

describe("editorAiActions text extraction utils", () => {
  it("extracts AI text fields from nested or flat responses", () => {
    expect(generatedChapterContent({ data: { content: "章节" } })).toBe("章节");
    expect(continuationSuggestion({ suggestion: "继续写" })).toBe("继续写");
    expect(consistencyIssues({ data: { issues: "无明显问题" } })).toBe(
      "无明显问题",
    );
    expect(consistencyQuality({ quality: { score: 88 } })).toEqual({
      score: 88,
    });
    expect(summaryText({ data: { summary: "摘要" } })).toBe("摘要");
  });
});
