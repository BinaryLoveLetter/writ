import { describe, expect, it } from "vitest";
import {
  diagnosticNovelTarget,
  stripApiPrefix,
} from "../utils/batchGenerationView";

describe("batchGenerationView action target utils", () => {
  it("derives diagnostic action targets", () => {
    expect(stripApiPrefix("/api/generator/resume/task-1")).toBe(
      "/generator/resume/task-1",
    );
    expect(
      diagnosticNovelTarget({
        novel_id: "novel-1",
        target: "/api/novels/novel-2",
      }),
    ).toBe("/novels/novel-1");
    expect(diagnosticNovelTarget({ target: "/api/novels/novel-2" })).toBe(
      "/novels/novel-2",
    );
  });
});
