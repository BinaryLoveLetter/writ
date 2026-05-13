import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { useGenerator } from "../composables/useGenerator";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

class MockWebSocket {
  constructor(url) {
    this.url = url;
  }

  close() {}
}

describe("useGenerator pipeline flow", () => {
  const originalWebSocket = globalThis.WebSocket;

  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
    globalThis.WebSocket = MockWebSocket;
    Object.defineProperty(globalThis.URL, "createObjectURL", {
      value: vi.fn(() => "blob:generator-export"),
      configurable: true,
    });
    Object.defineProperty(globalThis.URL, "revokeObjectURL", {
      value: vi.fn(),
      configurable: true,
    });
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  });

  afterEach(() => {
    vi.useRealTimers();
    globalThis.WebSocket = originalWebSocket;
    vi.restoreAllMocks();
  });

  it("starts generation and controls pause/continue state", async () => {
    axios.post
      .mockResolvedValueOnce({
        data: {
          data: {
            task_id: "task-1",
            message: "任务已启动",
            generation_mode: "sequential",
          },
        },
      })
      .mockResolvedValueOnce({ data: { data: { message: "任务已暂停" } } })
      .mockResolvedValueOnce({ data: { data: { message: "任务已继续" } } });

    const generator = useGenerator({ value: "novel-1" });

    await generator.startGeneration();
    await generator.pauseTask();
    await generator.continueTask();

    expect(axios.post).toHaveBeenNthCalledWith(
      1,
      "/generator/start",
      expect.objectContaining({
        novel_id: "novel-1",
        chapter_timeout_seconds: 600,
      }),
    );
    expect(axios.post).toHaveBeenNthCalledWith(2, "/generator/pause/task-1");
    expect(axios.post).toHaveBeenNthCalledWith(3, "/generator/continue/task-1");
    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
    expect(
      generator.logs.value.some((log) => log.message.includes("任务已暂停")),
    ).toBe(true);
    expect(
      generator.logs.value.some((log) => log.message.includes("任务已继续")),
    ).toBe(true);
  });

  it("fetches checkpoints and resumes from a checkpoint task", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: [
          {
            task_id: "task-old",
            novel_id: "novel-1",
            completed_chapters: 3,
            total_chapters: 5,
          },
        ],
      },
    });
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          task_id: "task-old",
          resumed_from_chapter: 4,
          message: "已从第4章恢复生成任务",
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });

    await generator.fetchCheckpoints();
    const result = await generator.resumeFromCheckpoint("task-old");

    expect(axios.get).toHaveBeenCalledWith("/generator/checkpoints");
    expect(axios.post).toHaveBeenCalledWith("/generator/resume/task-old");
    expect(generator.checkpoints.value[0].novel_id).toBe("novel-1");
    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
    expect(result.resumed_from_chapter).toBe(4);
  });

  it("syncs paused state from pipeline generation progress", async () => {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          pipeline_id: "pipeline-2",
          novel_id: "novel-1",
        },
      },
    });
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            pipeline_id: "pipeline-2",
            status: "generating",
            novel_id: "novel-1",
            steps: [],
            error: null,
            generation_progress: {
              task_id: "task-2",
              status: "paused",
              progress_percent: 25,
              completed_chapters: 1,
              failed_chapters: 0,
              estimated_time_remaining: 300,
            },
            next_actions: [],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            pipeline_id: "pipeline-2",
            status: "generating",
            novel_id: "novel-1",
            steps: [],
            error: null,
            generation_progress: {
              task_id: "task-2",
              status: "running",
              progress_percent: 30,
              completed_chapters: 1,
              failed_chapters: 0,
              estimated_time_remaining: 260,
            },
            next_actions: [],
          },
        },
      });

    const generator = useGenerator({ value: "novel-1" });

    await generator.oneClickGenerate({ title: "测试小说" });
    await vi.advanceTimersByTimeAsync(3000);

    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(true);

    await vi.advanceTimersByTimeAsync(3000);

    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
  });

  it("polls one-click pipeline status and exposes follow-up actions", async () => {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          pipeline_id: "pipeline-1",
          novel_id: "novel-1",
        },
      },
    });
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          pipeline_id: "pipeline-1",
          status: "completed_with_issues",
          novel_id: "novel-1",
          steps: [],
          error: null,
          generation_progress: {
            task_id: "task-1",
            progress_percent: 66.7,
            completed_chapters: 2,
            failed_chapters: 1,
            estimated_time_remaining: 120,
          },
          next_actions: [
            {
              action: "review_failed_chapters",
              description: "查看缺失或失败章节，修复后再运行发布检查。",
            },
          ],
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });

    await generator.oneClickGenerate({ title: "测试小说" });
    await vi.advanceTimersByTimeAsync(3000);

    expect(axios.post).toHaveBeenCalledWith("/generator/one-click", {
      title: "测试小说",
    });
    expect(axios.get).toHaveBeenCalledWith("/generator/pipeline/pipeline-1");
    expect(generator.pipelineId.value).toBe("pipeline-1");
    expect(generator.pipelineStatus.value.status).toBe("completed_with_issues");
    expect(generator.pipelineNextActions.value[0].action).toBe(
      "review_failed_chapters",
    );
    expect(generator.completedChapters.value).toBe(2);
    expect(generator.failedChapters.value).toBe(1);
    expect(generator.isGenerating.value).toBe(false);
    expect(
      generator.logs.value.some((log) => log.message.includes("存在失败章节")),
    ).toBe(true);
  });

  it("runs publish-readiness follow-up actions from normalized API targets", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          passed: true,
          score: 93,
          summary: {
            blockers: 0,
            warnings: 1,
          },
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });
    const result = await generator.runPipelineAction({
      action: "publish_readiness",
      method: "GET",
      target: "/api/novels/novel-1/publish-readiness",
      description: "运行发布前硬性检查",
    });

    expect(axios.get).toHaveBeenCalledWith("/novels/novel-1/publish-readiness");
    expect(result.score).toBe(93);
    expect(generator.pipelineActionResult.value.action).toBe(
      "publish_readiness",
    );
    expect(
      generator.logs.value.some((log) => log.message.includes("发布检查通过")),
    ).toBe(true);
  });

  it("previews post-generation self-check queue follow-up actions", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          dry_run: true,
          content_included: false,
          summary: {
            total_items: 2,
            estimated_total_llm_calls: 2,
          },
          items: [
            { chapter_number: 1, status: "missing" },
            { chapter_number: 2, status: "invalid" },
          ],
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });
    const result = await generator.runPipelineAction({
      action: "self_check_queue",
      method: "GET",
      target: "/api/chapters/self-check-queue/novel-1?action_type=all&limit=20",
      description: "Preview self-check queue",
    });

    expect(axios.get).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1?action_type=all&limit=20",
    );
    expect(result.dry_run).toBe(true);
    expect(result.content_included).toBe(false);
    expect(generator.pipelineActionResult.value.action).toBe(
      "self_check_queue",
    );
    expect(
      generator.logs.value.some((log) =>
        log.message.includes("自检队列预览完成"),
      ),
    ).toBe(true);
  });

  it("runs export follow-up actions and triggers a browser download", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          ready: true,
          export: {
            content: "导出正文",
            format: "txt",
            filename: "测试小说.txt",
            mime_type: "text/plain",
          },
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });
    const result = await generator.runPipelineAction({
      action: "export",
      method: "GET",
      target: "/api/novels/novel-1/publish-export?format=txt",
      description: "导出 TXT",
    });

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/publish-export?format=txt",
    );
    expect(globalThis.URL.createObjectURL).toHaveBeenCalled();
    expect(HTMLAnchorElement.prototype.click).toHaveBeenCalled();
    expect(result).toEqual({ ready: true, format: "txt", downloaded: true });
    expect(
      generator.logs.value.some((log) => log.message.includes("TXT 导出")),
    ).toBe(true);
  });

  it("blocks export follow-up downloads when publish gate fails", async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          ready: false,
          export: null,
          readiness: {
            passed: false,
            summary: {
              blockers: 1,
              warnings: 2,
            },
          },
        },
      },
    });

    const generator = useGenerator({ value: "novel-1" });
    const result = await generator.runPipelineAction({
      action: "export",
      method: "GET",
      target: "/api/novels/novel-1/publish-export?format=txt",
      description: "导出 TXT",
    });

    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/publish-export?format=txt",
    );
    expect(globalThis.URL.createObjectURL).not.toHaveBeenCalled();
    expect(HTMLAnchorElement.prototype.click).not.toHaveBeenCalled();
    expect(result.ready).toBe(false);
    expect(
      generator.logs.value.some((log) => log.message.includes("已阻止导出")),
    ).toBe(true);
  });
});
