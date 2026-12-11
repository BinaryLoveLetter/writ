import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import QualityReportOverview from "../components/editor-quality/QualityReportOverview.vue";

describe("QualityReportOverview", () => {
  it("shows unknown dimensions without fabricating scores", () => {
    const wrapper = mount(QualityReportOverview, {
      props: {
        qualityReport: {
          overall_score: null,
          dimensions: [
            { dimension_key: "logic", score: null, status: "unknown" },
            { dimension_key: "character", score: 82, status: "pass" },
          ],
        },
      },
    });

    expect(wrapper.text()).toContain("逻辑");
    expect(wrapper.text()).toContain("未知");
    expect(wrapper.text()).toContain("82");
    expect(wrapper.html()).toContain("width: 0%");
  });
});
