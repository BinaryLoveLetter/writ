import { describe, it, expect, beforeEach } from "vitest";
import {
  mountChapterInterventionAfterLoad,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("emits chapter actions", async () => {
    const wrapper = await mountChapterInterventionAfterLoad();

    const buttons = wrapper.findAll("button");
    await buttons.find((button) => button.text() === "编辑").trigger("click");
    await buttons.find((button) => button.text() === "清单").trigger("click");
    await buttons.find((button) => button.text() === "审计").trigger("click");

    expect(wrapper.emitted("open-chapter")).toEqual([[1]]);
    expect(wrapper.emitted("run-checklist")).toEqual([[1]]);
    expect(wrapper.emitted("run-quality-check")).toEqual([[1]]);
  });
});
