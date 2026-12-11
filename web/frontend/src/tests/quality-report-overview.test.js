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

  it("emits explicit recheck and revision actions", async () => {
    const wrapper = mount(QualityReportOverview, {
      props: {
        qualityReport: {
          chapter_number: 3,
          revision_target: {
            chapter_number: 3,
            artifact_id: "artifact-1",
            dimension_keys: ["logic"],
          },
          dimensions: [],
        },
      },
    });

    await wrapper.get('[data-testid="quality-recheck"]').trigger("click");
    await wrapper
      .get('[data-testid="quality-request-revision"]')
      .trigger("click");

    expect(wrapper.emitted("recheck-quality")).toHaveLength(1);
    expect(wrapper.emitted("request-revision")[0][0]).toMatchObject({
      chapter_number: 3,
      artifact_id: "artifact-1",
      dimension_keys: ["logic"],
    });
  });
});
