import { describe, expect, it } from "vitest";
import { aiProbabilityPercent } from "../utils/editorQualityTools";

describe("editor quality display utils", () => {
  it("formats AI probability", () => {
    expect(aiProbabilityPercent({ ai_probability: 0.378 })).toBe("37.8");
    expect(aiProbabilityPercent({})).toBe("0.0");
  });
});
