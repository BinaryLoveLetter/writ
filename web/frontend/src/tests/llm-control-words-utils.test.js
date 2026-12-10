import { describe, expect, it } from "vitest";
import { formatLlmControlWords } from "../utils/llmControlView";

describe("llmControlView word utils", () => {
  it("formats LLM control word counts", () => {
    expect(formatLlmControlWords(9000)).toBe("9,000 字");
    expect(formatLlmControlWords(24000)).toBe("2.4 万字");
    expect(formatLlmControlWords(undefined)).toBe("0 字");
  });
});
