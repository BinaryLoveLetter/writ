import { describe, expect, it } from "vitest";
import {
  batchEventsParams,
  batchExportSummaryParams,
  batchListParams,
} from "../utils/batchGenerationView";

describe("batchGenerationView request params utils", () => {
  it("builds batch request params", () => {
    expect(batchListParams({ status: "completed", limit: 25 })).toEqual({
      status: "completed",
      limit: 25,
    });
    expect(batchEventsParams()).toEqual({ limit: 50 });
    expect(batchExportSummaryParams("epub")).toEqual({ format: "epub" });
  });
});
