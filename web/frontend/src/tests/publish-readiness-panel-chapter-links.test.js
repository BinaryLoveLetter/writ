import { describe, it, expect, beforeEach } from "vitest";
import {
  mountPublishReadinessAfterLoad,
  resetPublishReadinessMocks,
} from "./publish-readiness-panel-test-utils";

describe("PublishReadinessPanel chapter links", () => {
  beforeEach(() => {
    resetPublishReadinessMocks();
  });

  it("emits a chapter number from issue chapter links", async () => {
    const wrapper = await mountPublishReadinessAfterLoad();

    await wrapper
      .get('[data-testid="readiness-chapter-link"]')
      .trigger("click");

    expect(wrapper.emitted("open-chapter-number")).toEqual([[2]]);
  });
});
