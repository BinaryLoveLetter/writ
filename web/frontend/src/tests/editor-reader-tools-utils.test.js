import { describe, expect, it } from "vitest";
import { readerSimulationResult } from "../utils/editorReaderTools";

describe("editorReaderTools utils", () => {
  it("normalizes reader simulation payloads", () => {
    expect(readerSimulationResult({ data: { score: 88 } })).toEqual({
      score: 88,
    });
    expect(readerSimulationResult({ score: 88 }, { score: 0 })).toEqual({
      score: 0,
    });
    expect(readerSimulationResult(null, { score: 0 })).toEqual({ score: 0 });
  });
});
