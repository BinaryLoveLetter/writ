import { describe, expect, it } from "vitest";
import { formatGeneratorCheckpointTime } from "../utils/generatorView";

describe("generator view checkpoint time fallback utils", () => {
  it("returns invalid checkpoint time values unchanged", () => {
    expect(formatGeneratorCheckpointTime("not-a-date")).toBe("not-a-date");
  });
});
