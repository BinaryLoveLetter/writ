import { describe, expect, it } from "vitest";
import {
  maintenanceResponseData,
  successfulMaintenanceResponseData,
} from "../utils/referenceMaintenance";

describe("referenceMaintenance response utils", () => {
  it("normalizes maintenance response data", () => {
    expect(maintenanceResponseData({ data: { imported: 2 } })).toEqual({
      imported: 2,
    });
    expect(maintenanceResponseData({ imported: 1 })).toEqual({ imported: 1 });
    expect(maintenanceResponseData(null, { imported: 0 })).toEqual({
      imported: 0,
    });

    const result = { message: "删除完成" };
    expect(
      successfulMaintenanceResponseData({ success: true, data: result }),
    ).toBe(result);
    expect(successfulMaintenanceResponseData(result)).toBe(result);
    expect(
      successfulMaintenanceResponseData({ success: false, data: result }),
    ).toBeNull();
    expect(
      successfulMaintenanceResponseData(
        { success: false, data: result },
        { fallback: true },
      ),
    ).toEqual({ fallback: true });
  });
});
