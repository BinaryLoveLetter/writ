export const batchDiagnosticsPayload = () => ({
  batch_id: "batch-1",
  batch_status: "completed_with_issues",
  summary: {
    failed_items: 1,
    completed_with_issues: 0,
    resumable_items: 1,
    blocked_exports: 0,
  },
  items: [
    {
      item_id: "item-1",
      novel_id: "novel-1",
      status: "failed",
      failed_chapters: [3],
      recommended_actions: [
        { code: "retry_failed_item", label: "重试失败作品" },
      ],
    },
  ],
});

export const batchExportSummaryPayload = (overrides = {}) => ({
  batch_id: "batch-1",
  exportable_count: 1,
  blocked_count: 0,
  failed_count: 0,
  items: [
    {
      novel_id: "novel-1",
      exportable: true,
      export_target: "/api/novels/novel-1/publish-export?format=txt",
    },
  ],
  content_included: false,
  ...overrides,
});

export const batchPanelExportSummaryPayload = () =>
  batchExportSummaryPayload({
    warning_count: 0,
    items: [
      {
        item_id: "item-1",
        novel_id: "novel-1",
        exportable: true,
        export_target: "/api/novels/novel-1/publish-export?format=txt",
        reason: "ready",
      },
    ],
  });

export const batchCostReportPayload = (overrides = {}) => ({
  batch_id: "batch-1",
  estimate: { total_chapters: 10, estimated_total_calls: 11 },
  actual: { completed_chapters: 8, failed_chapters: 2 },
  variance: { chapter_completion_rate: 0.8 },
  ...overrides,
});

export const batchPanelCostReportPayload = () =>
  batchCostReportPayload({
    estimate: { total_chapters: 3 },
    actual: { completed_chapters: 3, failed_chapters: 0 },
    variance: { chapter_completion_rate: 1 },
  });
