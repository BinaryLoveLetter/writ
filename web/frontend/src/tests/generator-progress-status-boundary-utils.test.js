import { describe, expect, it } from "vitest";
import { isRunningGenerationStatus } from "../utils/generatorProgress";

describe("generatorProgress status boundary utils", () => {
  it("treats completed generation status as inactive", () => {
    expect(isRunningGenerationStatus("completed")).toBe(false);
  });
});
