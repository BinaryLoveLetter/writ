import { describe, expect, it } from "vitest";
import {
  exportContent,
  exportResponseData,
} from "../utils/novelGenerationExport";

describe("novel export file utils", () => {
  it("normalizes export data", () => {
    expect(exportResponseData({ data: { content: "全文" } })).toEqual({
      content: "全文",
    });
    expect(exportResponseData("全文")).toBe("全文");
    expect(exportContent({ content: "全文" })).toBe("全文");
    expect(exportContent("全文")).toBe("全文");
  });
});
