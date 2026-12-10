import { describe, expect, it } from "vitest";
import { isRunningGenerationStatus } from "../utils/generatorView";

describe("generatorView progress utils", () => {
  it("re-exports generator running status helper", () => {
    expect(isRunningGenerationStatus("paused")).toBe(true);
  });
});
