import { describe, expect, it } from "vitest";
import { formatLlmControlNumber } from "../utils/llmControlView";

describe("llmControlView", () => {
  it("formats LLM control numbers", () => {
    expect(formatLlmControlNumber(0)).toBe("0");
    expect(formatLlmControlNumber(62000)).toBe("62,000");
    expect(formatLlmControlNumber(null)).toBe("0");
  });
});
