import { describe, expect, it } from "vitest";
import { errorDetail } from "../utils/referenceImport";

describe("referenceImport error utils", () => {
  it("reads API error details with fallback text", () => {
    expect(errorDetail({ response: { data: { detail: "目录不存在" } } })).toBe(
      "目录不存在",
    );
    expect(errorDetail({}, "失败")).toBe("失败");
  });
});
