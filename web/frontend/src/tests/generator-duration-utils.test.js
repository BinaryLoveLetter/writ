import { describe, expect, it } from "vitest";
import { formatDuration } from "../utils/generatorActions";

describe("generator duration utils", () => {
  it("formats durations with second and minute labels", () => {
    expect(formatDuration(30)).toBe("30秒");
    expect(formatDuration(120)).toBe("2分钟");
  });
});
