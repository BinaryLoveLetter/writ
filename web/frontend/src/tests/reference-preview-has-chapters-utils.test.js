import { describe, expect, it } from "vitest";
import { hasChapters } from "../utils/referencePreview";

describe("referencePreview chapter availability utils", () => {
  it("detects chapter availability", () => {
    const chapters = [{ title: "第一章" }];

    expect(hasChapters({ data: { chapters } })).toBe(true);
    expect(hasChapters({ data: { chapters: [] } })).toBe(false);
  });
});
