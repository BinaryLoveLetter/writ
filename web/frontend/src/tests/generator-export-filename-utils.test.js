import { describe, expect, it } from "vitest";
import { formatExportFilename } from "../utils/generatorActions";

describe("generator export filename utils", () => {
  it("formats known export filename extensions", () => {
    expect(formatExportFilename("novel-1", "markdown")).toBe(
      "novel-novel-1.md",
    );
  });
});
