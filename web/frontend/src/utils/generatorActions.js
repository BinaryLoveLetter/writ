export function unwrapResponse(response) {
  return response?.data?.data || response?.data || {};
}

export function generatorStartPayload({
  novelId,
  config = {},
  selectedScale = "custom",
  volumes = [],
}) {
  const payload = {
    novel_id: novelId,
    start_chapter: config.start_chapter || 1,
    total_chapters: config.total_chapters,
    chapter_length: config.chapter_length,
    creativity: config.creativity,
    max_concurrent: config.max_concurrent,
    enable_quality_check: config.enable_quality_check,
    strict_publish_gate: config.strict_publish_gate,
    long_serial_mode: config.long_serial_mode,
    auto_retry: config.auto_retry,
    max_retries: config.max_retries,
    api_rate_limit: config.api_rate_limit,
    sequential_generation: config.sequential_generation,
    context_window: config.context_window,
    enable_volume_summary: config.enable_volume_summary,
    chapter_timeout_seconds: config.chapter_timeout_seconds,
    checkpoint_interval: config.checkpoint_interval,
  };

  if (selectedScale !== "custom") payload.scale = selectedScale;
  if (volumes.length > 0) payload.volumes = volumes;
  return payload;
}

export function generatorStartData(response) {
  return unwrapResponse(response);
}

export function baseOrigin() {
  if (typeof window !== "undefined" && window.location?.origin) {
    return window.location.origin;
  }
  return "http://localhost";
}

export function normalizeActionTarget(target = "") {
  if (!target) return "";
  let path = target;
  try {
    const parsed = new URL(target, baseOrigin());
    path = `${parsed.pathname}${parsed.search}`;
  } catch {
    // Keep the original target if URL parsing fails.
  }
  return path.startsWith("/api/") ? path.slice(4) : path;
}

export function formatExportFilename(novelId, format) {
  const extensionMap = {
    markdown: "md",
    json: "json",
    txt: "txt",
  };
  return `novel-${novelId || "export"}.${extensionMap[format] || format || "txt"}`;
}

export function downloadTextFile(content, filename, mimeType) {
  if (
    typeof document === "undefined" ||
    typeof URL === "undefined" ||
    typeof URL.createObjectURL !== "function"
  ) {
    return false;
  }
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  return true;
}

export function buildVolumeListItems(
  volumeCount,
  chaptersPerVolume,
  totalChapters,
) {
  const volumes = [];
  let chapterOffset = 1;
  for (let i = 1; i <= volumeCount; i++) {
    const isLast = i === volumeCount;
    const chaptersInVolume = isLast
      ? totalChapters - chapterOffset + 1
      : Math.min(chaptersPerVolume, totalChapters - chapterOffset + 1);
    volumes.push({
      volume_number: i,
      title: `第${i}卷`,
      outline: "",
      start_chapter: chapterOffset,
      end_chapter: chapterOffset + chaptersInVolume - 1,
      core_positioning: "",
      story_types: "",
      volume_theme: "",
    });
    chapterOffset += chaptersInVolume;
    if (chapterOffset > totalChapters) break;
  }
  return volumes;
}

export function formatDuration(seconds) {
  if (!seconds) return "--";
  if (seconds < 60) return `${seconds}秒`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`;
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  return `${hours}小时${mins}分钟`;
}

export function normalizeBackendVolumes(backendVolumes = []) {
  return backendVolumes.map((volume) => ({
    volume_number: volume.volume_number,
    title: volume.title || `第${volume.volume_number}卷`,
    outline: volume.outline || "",
    start_chapter: volume.start_chapter,
    end_chapter: volume.end_chapter,
    core_positioning: volume.core_positioning || "",
    story_types: volume.story_types || "",
    volume_theme: volume.volume_theme || "",
  }));
}

export function buildTerminalActions(novelId, status, failedCount = 0) {
  if (!novelId) return [];
  if (status === "completed" && Number(failedCount || 0) > 0) {
    return [
      {
        action: "review_failed_chapters",
        method: "GET",
        target: `/api/novels/health/${novelId}`,
        description: "查看缺失或失败章节，修复后再运行发布检查。",
      },
      {
        action: "resume_or_regenerate",
        method: "GET",
        target: "/api/generator/checkpoints",
        description:
          "检查是否有可恢复断点；没有断点时回到章节列表处理失败章节。",
      },
    ];
  }
  if (status === "completed") {
    return [
      {
        action: "self_check_queue",
        method: "GET",
        target: `/api/chapters/self-check-queue/${novelId}?action_type=all&limit=20`,
        description:
          "发布检查前预览生成后自检队列；这里只做 dry-run，真正执行仍需显式确认 LLM。",
      },
      {
        action: "publish_readiness",
        method: "GET",
        target: `/api/novels/${novelId}/publish-readiness`,
        description: "运行发布前硬性检查，确认完整度、质量门槛和规则审计结果。",
      },
      {
        action: "export",
        method: "GET",
        target: `/api/novels/${novelId}/publish-export?format=txt`,
        description: "发布检查通过后导出 TXT；未通过时不会下载半成品。",
      },
    ];
  }
  if (status === "failed" || status === "cancelled") {
    return [
      {
        action: "inspect_checkpoint",
        method: "GET",
        target: "/api/generator/checkpoints",
        description: "检查是否有可恢复断点。",
      },
    ];
  }
  return [];
}
