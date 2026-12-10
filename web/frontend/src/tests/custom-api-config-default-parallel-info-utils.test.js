import { describe, expect, it } from "vitest";
import { createDefaultParallelInfo } from "../utils/customApiConfig";

describe("customApiConfig default parallel info utils", () => {
  it("creates isolated default parallel info objects", () => {
    const parallelInfo = createDefaultParallelInfo();

    expect(parallelInfo).toEqual({
      enabled: false,
      writing_keys: 0,
      writing_throughput: 0,
      cost_report: null,
    });
    expect(createDefaultParallelInfo()).not.toBe(parallelInfo);
  });
});
