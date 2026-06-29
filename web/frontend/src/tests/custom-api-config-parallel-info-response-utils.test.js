import { describe, expect, it } from "vitest";
import {
  createDefaultParallelInfo,
  parallelInfoFromResponse,
} from "../utils/customApiConfig";

describe("customApiConfig parallel info response utils", () => {
  it("normalizes parallel info from API responses", () => {
    expect(
      parallelInfoFromResponse({
        data: {
          enabled: true,
          writing_keys: 2,
          writing_throughput: 30,
        },
      }),
    ).toEqual({
      enabled: true,
      writing_keys: 2,
      writing_throughput: 30,
      cost_report: null,
    });

    expect(parallelInfoFromResponse(null)).toEqual(createDefaultParallelInfo());
  });
});
