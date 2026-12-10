import { describe, expect, it } from "vitest";
import { exportFileMeta } from "../utils/novelGenerationExport";

describe("novel export file meta utils", () => {
  it("formats export file metadata", () => {
    expect(exportFileMeta("星河旧梦", "markdown")).toEqual({
      filename: "星河旧梦.md",
      mimeType: "text/markdown",
    });
    expect(exportFileMeta("星河旧梦", "txt")).toEqual({
      filename: "星河旧梦.txt",
      mimeType: "text/plain",
    });
  });
});
