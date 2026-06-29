import { describe, expect, it } from "vitest";
import { normalizeActionTarget } from "../utils/generatorActions";

describe("generator action target utils", () => {
  it("normalizes API targets", () => {
    expect(normalizeActionTarget("/api/novels/novel-1")).toBe(
      "/novels/novel-1",
    );
    expect(
      normalizeActionTarget("https://example.test/api/novels/novel-1?a=1"),
    ).toBe("/novels/novel-1?a=1");
    expect(normalizeActionTarget("")).toBe("");
  });
});
