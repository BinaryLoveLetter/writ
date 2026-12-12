import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ReferenceSettingsField from "../components/ReferenceSettingsField.vue";

describe("ReferenceSettingsField", () => {
  it("shows imported but unanalyzed references as selectable", () => {
    const wrapper = mount(ReferenceSettingsField, {
      props: {
        referenceMode: "manual",
        availableRefs: [
          {
            id: "pending-ref",
            title: "待分析作品",
            analysis_status: "pending",
            style_notes: "",
          },
        ],
        selectedRefIds: [],
      },
    });

    expect(wrapper.text()).toContain("待分析作品");
    expect(wrapper.text()).toContain("待分析");
    expect(wrapper.text()).toContain("未分析作品也可选");
  });
});
