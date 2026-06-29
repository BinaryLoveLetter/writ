import { describe, expect, it } from "vitest";
import { fullTextPath, nextPreviewOffset } from "../utils/referencePreview";

describe("referencePreview path utils", () => {
  it("builds full-text paths and next offsets", () => {
    expect(fullTextPath("ref-1")).toBe(
      "/references/ref-1/full-text?offset=0&limit=100000",
    );
    expect(fullTextPath("ref-1", 200, 500)).toBe(
      "/references/ref-1/full-text?offset=200&limit=500",
    );
    expect(nextPreviewOffset(10, "正文")).toBe(12);
  });
});
