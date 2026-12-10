import { describe, expect, it } from "vitest";
import { formatExportFilename } from "../utils/generatorActions";

describe("generator export filename boundary utils", () => {
  it("formats fallback and custom export filename extensions", () => {
    expect(formatExportFilename("", "txt")).toBe("novel-export.txt");
    expect(formatExportFilename("novel-1", "epub")).toBe("novel-novel-1.epub");
  });
});
