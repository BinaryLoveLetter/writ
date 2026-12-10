import { describe, expect, it } from "vitest";
import {
  operationsSummaryUrl,
  workspaceResponseData,
} from "../utils/productWorkspaceView";

describe("productWorkspaceView response utilities", () => {
  it("normalizes workspace response data and operations URLs", () => {
    expect(workspaceResponseData({ data: { score: 76 } })).toEqual({
      score: 76,
    });
    expect(workspaceResponseData(null, [])).toEqual([]);
    expect(operationsSummaryUrl()).toBe("/generator/operations-summary");
    expect(operationsSummaryUrl("novel 1")).toBe(
      "/generator/operations-summary?novel_id=novel%201",
    );
  });
});
