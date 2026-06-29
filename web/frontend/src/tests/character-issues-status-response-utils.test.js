import { describe, expect, it } from "vitest";
import { characterStatusListFromResponse } from "../utils/characterIssuesView";

describe("characterIssuesView status response utils", () => {
  it("normalizes character status lists", () => {
    const statusList = [{ id: "status-1", name: "主角" }];

    expect(characterStatusListFromResponse({ data: statusList })).toEqual(
      statusList,
    );
    expect(characterStatusListFromResponse({ data: { items: [] } })).toEqual(
      [],
    );
  });
});
