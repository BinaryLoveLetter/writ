import { describe, expect, it } from "vitest";
import { formatDuration } from "../utils/generatorActions";

describe("generator duration hour utils", () => {
  it("formats durations with hour labels", () => {
    expect(formatDuration(3660)).toBe("1小时1分钟");
  });
});
