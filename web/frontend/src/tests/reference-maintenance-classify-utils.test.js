import { describe, expect, it } from "vitest";
import {
  batchClassifyToastLevel,
  batchClassifyToastMessage,
} from "../utils/referenceMaintenance";

describe("referenceMaintenance classify utils", () => {
  it("formats classification toast output", () => {
    expect(
      batchClassifyToastMessage({
        total_unclassified: 8,
        classified: 5,
      }),
    ).toBe("分类完成：共 8 部未分类，成功分类 5 部");
    expect(batchClassifyToastLevel({ classified: 5 })).toBe("success");
    expect(batchClassifyToastLevel({ classified: 0 })).toBe("info");
  });
});
