import { describe, expect, it } from "vitest";
import { appendFilesToFormData } from "../utils/referenceImport";

function file(name) {
  return new File(["content"], name, { type: "text/plain" });
}

describe("referenceImport utils", () => {
  it("appends files with configurable field names", () => {
    const formData = appendFilesToFormData(new FormData(), [
      file("one.txt"),
      file("two.pdf"),
    ]);

    expect(formData.getAll("files").map((item) => item.name)).toEqual([
      "one.txt",
      "two.pdf",
    ]);

    const singleFormData = appendFilesToFormData(
      new FormData(),
      [file("single.txt")],
      "file",
    );
    expect(singleFormData.get("file").name).toBe("single.txt");
  });
});
