import { describe, expect, it } from "vitest";
import { narrativeResponseData } from "../utils/editorNarrativeTools";

describe("editorNarrativeTools utils", () => {
  it("normalizes generic narrative response data", () => {
    expect(narrativeResponseData({ data: { value: 1 } })).toEqual({
      value: 1,
    });
    expect(narrativeResponseData({ value: 2 })).toEqual({ value: 2 });
    expect(narrativeResponseData(null, { value: 0 })).toEqual({ value: 0 });
  });
});
