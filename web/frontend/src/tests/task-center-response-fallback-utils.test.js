import { describe, expect, it } from "vitest";
import { taskCenterResponseData } from "../utils/taskCenter";

describe("taskCenter response fallback utils", () => {
  it("uses fallback for null data envelopes", () => {
    expect(taskCenterResponseData({ data: null }, { fallback: true })).toEqual({
      fallback: true,
    });
  });

  it("uses fallback for null responses", () => {
    expect(taskCenterResponseData(null, { fallback: true })).toEqual({
      fallback: true,
    });
  });
});
