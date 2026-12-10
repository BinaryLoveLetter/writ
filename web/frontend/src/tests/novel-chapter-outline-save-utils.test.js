import { describe, expect, it } from "vitest";
import { outlineSavePayload } from "../utils/novelChapterOutlines";

describe("novel chapter outline save utils", () => {
  it("builds outline save payloads with empty string fallbacks", () => {
    expect(outlineSavePayload({ title: "伏笔回收" })).toEqual({
      title: "伏笔回收",
      outline: "",
    });
  });
});
