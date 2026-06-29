import { describe, expect, it } from "vitest";
import {
  exportDatabasePath,
  exportDatabasePayload,
  exportDatabaseToastMessage,
  importDatabasePayload,
} from "../utils/databaseManagerView";

describe("databaseManagerView transfer utils", () => {
  it("builds transfer payloads and export messages", () => {
    expect(exportDatabasePayload("D:/backup.db")).toEqual({
      target_path: "D:/backup.db",
    });
    expect(exportDatabasePayload("")).toEqual({ target_path: undefined });
    expect(importDatabasePayload("D:/source.db")).toEqual({
      source_path: "D:/source.db",
    });
    expect(exportDatabasePath({ data: { export_path: "D:/out.db" } })).toBe(
      "D:/out.db",
    );
    expect(exportDatabasePath({ export_path: "D:/flat.db" })).toBe(
      "D:/flat.db",
    );
    expect(
      exportDatabaseToastMessage({ data: { export_path: "D:/out.db" } }),
    ).toBe("导出成功: D:/out.db");
  });
});
