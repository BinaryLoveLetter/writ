import { describe, expect, it } from "vitest";
import { characterResponseData } from "../utils/characterIssuesView";

describe("characterIssuesView response utils", () => {
  it("normalizes character response payloads", () => {
    const statusList = [{ id: "status-1", name: "主角" }];
    const fallback = { ok: false };

    expect(characterResponseData({ data: statusList })).toBe(statusList);
    expect(characterResponseData(null, fallback)).toBe(fallback);
  });
});
