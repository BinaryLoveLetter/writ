import { describe, expect, it } from "vitest";
import { formatGeneratorCheckpointTime } from "../utils/generatorView";

describe("generator view checkpoint time utils", () => {
  it("formats checkpoint time values", () => {
    expect(formatGeneratorCheckpointTime("2026-06-15T00:00:00Z")).toContain(
      "2026",
    );
  });
});
