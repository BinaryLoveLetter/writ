import { describe, expect, it } from "vitest";
import {
  duplicateScanToastLevel,
  duplicateScanToastMessage,
} from "../utils/referenceMaintenance";

describe("reference duplicate toast utils", () => {
  it("formats duplicate scan toast output", () => {
    expect(duplicateScanToastMessage([], {})).toBe("🎉 未发现重复小说！");
    expect(duplicateScanToastLevel([])).toBe("success");

    expect(
      duplicateScanToastMessage([{}], {
        content_exact_groups: 1,
        title_exact_groups: 2,
        content_similar_groups: 3,
        title_fuzzy_groups: 4,
      }),
    ).toBe("发现 1组内容相同、2组标题相同、3组内容相似、4组标题相似");
    expect(duplicateScanToastLevel([{}])).toBe("info");
  });
});
