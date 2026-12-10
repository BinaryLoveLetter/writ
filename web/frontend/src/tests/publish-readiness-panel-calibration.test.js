import { describe, it, expect, beforeEach } from "vitest";
import { calibrationReportPayload } from "./publish-readiness-payloads";
import {
  axios,
  flushPublishReadinessPromises,
  mountPublishReadinessPanel,
  queueCalibrationReport,
  queueCalibrationSave,
  queueEmptyCalibrationReport,
  queuePublishReadiness,
  resetPublishReadinessMocks,
} from "./publish-readiness-panel-test-utils";

describe("PublishReadinessPanel calibration", () => {
  beforeEach(() => {
    resetPublishReadinessMocks();
  });

  it("applies manual review recommendations into the calibration form", async () => {
    queuePublishReadiness();
    queueEmptyCalibrationReport();

    const wrapper = await mountPublishReadinessPanel();

    await wrapper.get('[data-testid="manual-review-apply"]').trigger("click");
    await flushPublishReadinessPromises();

    expect(
      wrapper.get('[data-testid="readiness-calibration-form"]').exists(),
    ).toBe(true);
    expect(
      wrapper.get('[data-testid="calibration-verdict"]').element.value,
    ).toBe("needs_edit");
    expect(wrapper.get('[data-testid="calibration-tags"]').element.value).toBe(
      "章节偏短, 结尾钩子不足",
    );
    expect(
      wrapper.get('[data-testid="calibration-notes"]').element.value,
    ).toContain("#2");
  });

  it("saves a manual calibration record without manuscript content", async () => {
    queuePublishReadiness();
    const calibrationReport = calibrationReportPayload();
    queueCalibrationReport(calibrationReport);
    queueCalibrationReport(calibrationReport);
    queueCalibrationSave();

    const wrapper = await mountPublishReadinessPanel();

    await wrapper
      .get('[data-testid="readiness-calibration-toggle"]')
      .trigger("click");
    await flushPublishReadinessPromises();
    await wrapper.get('[data-testid="calibration-verdict"]').setValue("reject");
    await wrapper
      .get('[data-testid="calibration-reviewer"]')
      .setValue("tester");
    await wrapper
      .get('[data-testid="calibration-tags"]')
      .setValue("节奏慢, 人设弱");
    await wrapper
      .get('[data-testid="calibration-notes"]')
      .setValue("只保存结论，不粘贴正文");
    await wrapper.get('[data-testid="calibration-submit"]').trigger("click");
    await flushPublishReadinessPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/novels/novel-1/publish-calibrations",
      {
        manual_verdict: "reject",
        reviewer: "tester",
        notes: "只保存结论，不粘贴正文",
        issue_tags: ["节奏慢", "人设弱"],
      },
    );
    expect(wrapper.get('[data-testid="calibration-saved"]').text()).toContain(
      "已保存",
    );
    expect(wrapper.get('[data-testid="calibration-report"]').text()).toContain(
      "校准摘要",
    );
    expect(wrapper.get('[data-testid="calibration-report"]').text()).toContain(
      "建议提高健康分",
    );
  });
});
