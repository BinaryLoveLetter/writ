export function publishReadinessPayload(overrides = {}) {
  return {
    passed: false,
    score: 42,
    novel_id: "novel-1",
    novel_title: "测试小说",
    summary: {
      target_chapters: 5,
      written_chapters: 3,
      progress_pct: 60,
      overall_health: 72,
      hook_rate: 50,
      conflict_rate: 40,
      outline_count: 2,
      character_count: 1,
      self_check_count: 0,
      avg_slop_score: 3.5,
      blockers: 1,
      warnings: 1,
    },
    issues: [
      {
        code: "progress.incomplete",
        severity: "blocker",
        message: "Progress is below required threshold.",
        suggestion: "Finish missing chapters.",
        chapter_number: null,
        evidence: "",
      },
      {
        code: "chapter.low_word_count",
        severity: "warning",
        message: "Chapter 2 is short.",
        suggestion: "Expand the chapter.",
        chapter_number: 2,
        evidence: "short sample",
      },
    ],
    ...overrides,
  };
}

export function manualReviewPlanPayload(overrides = {}) {
  return {
    llm_calls: false,
    content_included: false,
    recommended_verdict: "needs_edit",
    recommended_tags: ["章节偏短", "结尾钩子不足"],
    summary: {
      readiness_passed: false,
      readiness_score: 42,
      blockers: 1,
      warnings: 1,
      sample_count: 3,
      calibration_required: true,
    },
    sample_chapters: [
      {
        chapter_number: 2,
        title: "第2章",
        word_count: 900,
        reasons: ["chapter.low_word_count"],
      },
      {
        chapter_number: 1,
        title: "第1章",
        word_count: 1200,
        reasons: ["sample.baseline"],
      },
      {
        chapter_number: 3,
        title: "第3章",
        word_count: 1100,
        reasons: ["sample.baseline"],
      },
    ],
    checklist: [
      "抽看建议章节的开头、中段和结尾钩子，只记录结论，不复制正文。",
      "确认主角目标、冲突压力、章节承诺和下一章悬念是否连续。",
    ],
    ...overrides,
  };
}

export function calibrationReportPayload(overrides = {}) {
  return {
    total_records: 1,
    verdict_counts: { pass: 0, needs_edit: 1, reject: 0 },
    score_delta_avg: -12,
    threshold_advice: [{ level: "warning", message: "建议提高健康分。" }],
    records: [
      {
        id: "calibration-1",
        manual_verdict: "needs_edit",
        readiness_score: 42,
        issue_tags: ["节奏慢"],
      },
    ],
    ...overrides,
  };
}
