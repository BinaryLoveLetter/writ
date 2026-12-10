import { describe, expect, it } from "vitest";
import {
  watchFolderToastLevel,
  watchFolderToastMessage,
} from "../utils/referenceMaintenance";

describe("referenceMaintenance utils", () => {
  it("formats watch folder toast output", () => {
    expect(watchFolderToastMessage({ imported: 2, skipped: 1 })).toBe(
      "导入2部，跳过1部",
    );
    expect(watchFolderToastMessage({ message: "已导入新文件" })).toBe(
      "已导入新文件",
    );
    expect(watchFolderToastLevel({ imported: 2 })).toBe("success");
    expect(watchFolderToastLevel({ imported: 0 })).toBe("info");
  });
});
