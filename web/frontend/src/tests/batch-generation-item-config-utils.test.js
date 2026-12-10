import { describe, expect, it } from "vitest";
import {
  batchItemConfigWithPreset,
  batchItemConfigWithValue,
  batchFuseSummaryFromEvent,
  batchFuseSummaryText,
  batchRepairSummaryFromEvent,
  defaultBatchItemConfig,
  ensureBatchItemConfig,
  PRESET_CONFIGS,
  SCALE_PRESETS,
} from "../utils/batchGenerationView";

describe("batchGenerationView item config utils", () => {
  it("builds immutable batch item configs for create forms", () => {
    expect(defaultBatchItemConfig()).toEqual({
      scale: "short_story",
      total_chapters: 67,
      chapter_length: 3000,
      checkpoint_interval: 1,
      runtime_integrity_check_interval: 1,
      chapter_timeout_seconds: 600,
    });

    const initialConfigs = {};
    const withDefault = ensureBatchItemConfig(initialConfigs, "novel-1");
    expect(initialConfigs).toEqual({});
    expect(withDefault["novel-1"]).toEqual(defaultBatchItemConfig());
    expect(ensureBatchItemConfig(withDefault, "novel-1")).toBe(withDefault);

    const withPreset = batchItemConfigWithPreset(
      withDefault,
      "novel-1",
      "novella",
      { total_chapters: 24, chapter_length: 2500 },
    );
    expect(withPreset).toEqual({
      "novel-1": {
        ...defaultBatchItemConfig(),
        scale: "novella",
        total_chapters: 24,
        chapter_length: 2500,
      },
    });
    expect(withPreset).not.toBe(withDefault);

    expect(batchItemConfigWithPreset(withDefault, "novel-1", "x", null)).toBe(
      withDefault,
    );

    const withValue = batchItemConfigWithValue(
      withPreset,
      "novel-2",
      "chapter_timeout_seconds",
      900,
    );
    expect(withValue["novel-2"]).toEqual({
      chapter_timeout_seconds: 900,
    });
    expect(withPreset["novel-2"]).toBeUndefined();
  });

  it("exposes and applies the observation record 210-case batch preset", () => {
    expect(SCALE_PRESETS).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          value: "observation_210",
          label: "观察录210篇",
          detail: "210篇·7卷",
        }),
      ]),
    );
    expect(PRESET_CONFIGS.observation_210).toEqual({
      total_chapters: 210,
      chapter_length: 3000,
    });

    const withDefault = ensureBatchItemConfig({}, "novel-1");
    const withPreset = batchItemConfigWithPreset(
      withDefault,
      "novel-1",
      "observation_210",
      PRESET_CONFIGS.observation_210,
    );

    expect(withPreset["novel-1"]).toEqual({
      ...defaultBatchItemConfig(),
      scale: "observation_210",
      total_chapters: 210,
      chapter_length: 3000,
    });
  });

  it("formats runtime integrity fuse event metadata", () => {
    const summary = batchFuseSummaryFromEvent({
      event_type: "batch_integrity_fuse_tripped",
      message: "批次已熔断",
      payload: {
        reason: "稿件结构熔断",
        trigger_chapter_number: 41,
        completed_chapter_count: 41,
        runtime_integrity_check_interval: 2,
        cancelled_pending_items: 3,
        blocker_count: 1,
        issues: [{ code: "manuscript.near_duplicate_chapter" }],
      },
    });

    expect(summary).toEqual(
      expect.objectContaining({
        reason: "稿件结构熔断",
        trigger_chapter_number: 41,
        completed_chapter_count: 41,
        runtime_integrity_check_interval: 2,
        cancelled_pending_items: 3,
        blocker_count: 1,
        issue_codes: ["manuscript.near_duplicate_chapter"],
        content_included: false,
      }),
    );
    expect(batchFuseSummaryText(summary)).toContain("触发章节 #41");
    expect(batchFuseSummaryText(summary)).toContain("已取消剩余 3 个条目");
  });

  it("extracts retry-blocked repair plan metadata without evidence", () => {
    const summary = batchRepairSummaryFromEvent({
      event_type: "batch_retry_blocked",
      message: "重试前完整性预检阻断",
      payload: {
        reason: "仍有结构 blocker",
        blocked_novels: [
          {
            novel_id: "novel-1",
            blocker_count: 1,
            repair_plan_target:
              "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
            issues: [
              {
                code: "manuscript.low_progress_signal",
                evidence: "不应进入前端摘要",
              },
            ],
          },
        ],
      },
    });

    expect(summary).toEqual(
      expect.objectContaining({
        novel_id: "novel-1",
        repair_plan_target:
          "/api/novels/novel-1/longform-repair-plan?long_serial_mode=true",
        blocker_count: 1,
        issue_codes: ["manuscript.low_progress_signal"],
        content_included: false,
      }),
    );
    expect(JSON.stringify(summary)).not.toContain("不应进入前端摘要");
  });
});
