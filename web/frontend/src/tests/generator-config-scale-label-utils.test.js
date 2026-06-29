import { describe, expect, it } from "vitest";
import { scaleLabel } from "../utils/generatorConfig";

describe("generator config scale label utils", () => {
  it("derives labels from generator scale presets", () => {
    expect(scaleLabel("short_story")).toBe("20万短故事");
    expect(scaleLabel("unknown")).toBe("自定义");
  });
});
