import { describe, expect, it } from "vitest";
import { autoBackupSettingsFromResponse } from "../utils/databaseManagerView";

describe("databaseManagerView auto backup utils", () => {
  it("normalizes auto backup settings with fallback", () => {
    const fallback = { enabled: false };
    const settings = { enabled: true, frequency: "daily" };

    expect(autoBackupSettingsFromResponse({ data: settings }, fallback)).toBe(
      settings,
    );
    expect(autoBackupSettingsFromResponse(null, fallback)).toBe(fallback);
  });
});
