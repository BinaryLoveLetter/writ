import { describe, expect, it } from "vitest";
import { formatDatabaseSize } from "../utils/databaseManagerView";

describe("databaseManagerView size utils", () => {
  it("formats database and backup sizes", () => {
    expect(formatDatabaseSize(0)).toBe("0 B");
    expect(formatDatabaseSize(null)).toBe("0 B");
    expect(formatDatabaseSize(512)).toBe("512 B");
    expect(formatDatabaseSize(1024)).toBe("1 KB");
    expect(formatDatabaseSize(1536)).toBe("1.5 KB");
    expect(formatDatabaseSize(1024 * 1024)).toBe("1 MB");
  });
});
