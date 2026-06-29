import { describe, expect, it } from "vitest";
import { importToastLevel, importToastMessage } from "../utils/referenceImport";

describe("referenceImport import toast utils", () => {
  it("normalizes import toast messages and levels", () => {
    expect(importToastMessage({ message: "目录导入完成" })).toBe(
      "目录导入完成",
    );
    expect(importToastMessage({}, "链接导入完成")).toBe("链接导入完成");
    expect(importToastLevel({ fail_count: 1 })).toBe("warning");
    expect(importToastLevel({ failed: 1 })).toBe("warning");
    expect(importToastLevel({ fail_count: 0, failed: 0 })).toBe("success");
  });
});
