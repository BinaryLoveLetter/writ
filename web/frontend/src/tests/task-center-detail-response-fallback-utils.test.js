import { describe, expect, it } from "vitest";
import { taskDetailResponseData } from "../utils/taskCenter";

describe("taskCenter detail response fallback utils", () => {
  it("uses the default fallback for null task detail responses", () => {
    expect(taskDetailResponseData(null)).toEqual({});
  });

  it("uses custom fallback for null task detail responses", () => {
    expect(taskDetailResponseData(null, { fallback: true })).toEqual({
      fallback: true,
    });
  });
});
