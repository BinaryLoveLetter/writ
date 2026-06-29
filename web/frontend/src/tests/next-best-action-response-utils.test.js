import { describe, expect, it } from "vitest";
import { nextActionsFromResponse } from "../utils/nextBestActionView";

describe("nextBestActionView response utils", () => {
  it("normalizes nested and flat next action responses", () => {
    const actions = [{ type: "publish_blockers" }];
    const fallbackActions = [{ type: "fallback" }];

    expect(nextActionsFromResponse({ data: { actions } })).toBe(actions);
    expect(nextActionsFromResponse({ actions })).toBe(actions);
    expect(nextActionsFromResponse(null, fallbackActions)).toBe(
      fallbackActions,
    );
  });
});
