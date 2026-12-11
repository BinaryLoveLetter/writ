export function normalizeRevisionBatchItem(item = {}) {
  return {
    chapterNumber: Number(item.chapterNumber ?? item.chapter_number ?? 0),
    chapterId: item.chapterId ?? item.chapter_id ?? "",
    title: item.title || "",
    beforeContent: item.beforeContent ?? item.before_content ?? "",
    afterContent: item.afterContent ?? item.after_content ?? "",
    expectedContentVersion:
      item.expectedContentVersion ?? item.expected_content_version ?? "",
    qualityBefore: item.qualityBefore ?? item.quality_before ?? null,
    qualityAfter: item.qualityAfter ?? item.quality_after ?? null,
    dimensions: item.dimensions || [],
    diff: item.diff || {},
    status:
      item.status === "completed"
        ? "applied"
        : item.status || item.execution_status || "pending",
    revisionId: item.revisionId ?? item.revision_id ?? "",
    undoGroupId: item.undoGroupId ?? item.undo_group_id ?? "",
    error: item.error || item.apply_error || "",
    error_code: item.error_code || item.apply_error || "",
  };
}

export function normalizeRevisionBatchItems(items = []) {
  return (items || []).map(normalizeRevisionBatchItem);
}

export function revisionBatchPayload({
  items,
  selectedChapterNumbers,
  startChapter,
  endChapter,
  previewOnly = false,
  confirmApply = false,
  applyPolicy = "manual",
}) {
  const normalized = normalizeRevisionBatchItems(items);
  const selected = new Set(
    (
      selectedChapterNumbers || normalized.map((item) => item.chapterNumber)
    ).map(Number),
  );
  return {
    items: normalized
      .filter((item) => selected.has(item.chapterNumber))
      .map((item) => ({
        chapter_number: item.chapterNumber,
        chapter_id: item.chapterId,
        title: item.title,
        before_content: item.beforeContent,
        after_content: item.afterContent,
        expected_content_version: item.expectedContentVersion,
        quality_before: item.qualityBefore,
        quality_after: item.qualityAfter,
        dimensions: item.dimensions,
      })),
    start_chapter: startChapter ?? null,
    end_chapter: endChapter ?? null,
    chapter_numbers: [...selected].sort((left, right) => left - right),
    preview_only: previewOnly,
    confirm_apply: confirmApply,
    apply_policy: applyPolicy,
  };
}

export function revisionDiffSummary(item = {}) {
  const diff = item.diff || {};
  return {
    addedWords: Number(diff.added_words ?? diff.addedWords ?? 0),
    removedWords: Number(diff.removed_words ?? diff.removedWords ?? 0),
    changedParagraphs: Number(
      diff.changed_paragraphs ?? diff.changedParagraphs ?? 0,
    ),
    qualityBefore: diff.quality_before ?? item.qualityBefore ?? null,
    qualityAfter: diff.quality_after ?? item.qualityAfter ?? null,
    dimensions: diff.dimensions || item.dimensions || [],
  };
}

export function revisionHistoryStatusText(status) {
  return (
    {
      applied: "已应用",
      rolled_back: "已撤销",
      failed: "失败",
      pending: "待应用",
      preview_ready: "待预览",
    }[status] || "未知"
  );
}
