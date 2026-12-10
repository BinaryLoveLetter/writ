import { describe, it, expect, beforeEach } from "vitest";
import {
  mountNextBestActionAfterLoad,
  resetNextBestActionMocks,
} from "./next-best-action-panel-test-utils";

describe("NextBestActionPanel action routing", () => {
  beforeEach(() => {
    resetNextBestActionMocks();
  });

  it("routes action clicks to focused events", async () => {
    const wrapper = await mountNextBestActionAfterLoad();

    const rows = wrapper.findAll(".action-row");
    await rows[0].trigger("click");
    await rows[1].trigger("click");
    await rows[2].trigger("click");

    expect(wrapper.emitted("open-readiness")).toBeTruthy();
    expect(wrapper.emitted("open-generator")).toBeTruthy();
    expect(wrapper.emitted("open-chapter")).toEqual([[1]]);
  });
});
