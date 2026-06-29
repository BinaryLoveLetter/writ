import { describe, expect, it } from "vitest";
import {
  appendSupportedDropFiles,
  isSupportedDropFile,
} from "../utils/referenceImport";

function file(name) {
  return new File(["content"], name, { type: "text/plain" });
}

describe("referenceImport drop file utils", () => {
  it("keeps only supported drag-and-drop file formats", () => {
    expect(isSupportedDropFile("novel.txt")).toBe(true);
    expect(isSupportedDropFile("archive.azw3")).toBe(true);
    expect(isSupportedDropFile("cover.png")).toBe(false);

    const formData = appendSupportedDropFiles(new FormData(), [
      file("novel.txt"),
      file("cover.png"),
      file("page.html"),
    ]);

    expect(formData.getAll("files").map((item) => item.name)).toEqual([
      "novel.txt",
      "page.html",
    ]);
  });
});
