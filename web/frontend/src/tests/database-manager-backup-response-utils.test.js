import { describe, expect, it } from "vitest";
import {
  databaseBackupStrategyFromResponse,
  databaseBackupsFromResponse,
} from "../utils/databaseManagerView";

describe("databaseManagerView backup response utils", () => {
  it("normalizes database backup list and strategy responses", () => {
    expect(
      databaseBackupsFromResponse({ data: [{ filename: "a.db" }] }),
    ).toEqual([{ filename: "a.db" }]);
    expect(databaseBackupsFromResponse({ data: { items: [] } })).toEqual([]);
    expect(
      databaseBackupStrategyFromResponse({ data: { retention_days: 7 } }),
    ).toEqual({ retention_days: 7 });
  });
});
