import { describe, it, expect, vi } from "vitest";
import {
  createGenerator,
  getGeneratorAxios,
  getGeneratorToast,
  queueGeneratorGetResponse,
  queueGeneratorPostResponse,
  setupGeneratorTestHarness,
} from "./generator-test-utils";

describe("useGenerator pipeline flow", () => {
  setupGeneratorTestHarness();

  it("starts generation and controls pause/continue state", async () => {
    queueGeneratorGetResponse(readyGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());
    queueGeneratorPostResponse({
      task_id: "task-1",
      message: "任务已启动",
      generation_mode: "sequential",
    });
    queueGeneratorPostResponse({ message: "任务已暂停" });
    queueGeneratorPostResponse({ message: "任务已继续" });

    const generator = createGenerator();

    await generator.startGeneration();
    await generator.pauseTask();
    await generator.continueTask();

    const axios = getGeneratorAxios();
    expect(axios.get).toHaveBeenCalledWith(
      "/novels/novel-1/generation-readiness",
      {
        silent: true,
        params: {
          target_chapters: 67,
          chapter_length: 3000,
          long_serial_mode: false,
        },
      },
    );
    expect(axios.post).toHaveBeenNthCalledWith(
      1,
      "/config/preflight",
      {
        task_type: "generation",
        timeout_seconds: 20,
      },
    );
    expect(axios.post).toHaveBeenNthCalledWith(
      2,
      "/generator/start",
      expect.objectContaining({
        novel_id: "novel-1",
        start_chapter: 1,
        chapter_timeout_seconds: 600,
      }),
    );
    expect(axios.post).toHaveBeenNthCalledWith(3, "/generator/pause/task-1");
    expect(axios.post).toHaveBeenNthCalledWith(4, "/generator/continue/task-1");
    expect(generator.isGenerating.value).toBe(true);
    expect(generator.isPaused.value).toBe(false);
    expect(
      generator.logs.value.some((log) => log.message.includes("任务已暂停")),
    ).toBe(true);
    expect(
      generator.logs.value.some((log) => log.message.includes("任务已继续")),
    ).toBe(true);
  });

  it("restores and remembers local generator preferences", () => {
    window.localStorage.setItem(
      "writ.generator.preferences.v1",
      JSON.stringify({
        selectedScale: "custom",
        config: {
          total_chapters: 88,
          chapter_length: 3500,
          context_window: 8,
        },
        volumeList: [{ volume_number: 1, title: "自用卷" }],
      }),
    );

    const generator = createGenerator();

    expect(generator.restorePreferences()).toBe(true);
    expect(generator.selectedScale.value).toBe("custom");
    expect(generator.config.value).toEqual(
      expect.objectContaining({
        total_chapters: 88,
        chapter_length: 3500,
        context_window: 8,
        chapter_timeout_seconds: 600,
      }),
    );
    expect(generator.volumeList.value).toEqual([
      { volume_number: 1, title: "自用卷" },
    ]);

    generator.config.value = { ...generator.config.value, total_chapters: 99 };

    expect(generator.rememberPreferences()).toBe(true);
    expect(
      JSON.parse(window.localStorage.getItem("writ.generator.preferences.v1")),
    ).toEqual(
      expect.objectContaining({
        selectedScale: "custom",
        config: expect.objectContaining({ total_chapters: 99 }),
      }),
    );
  });

  it("shows actionable startup errors", async () => {
    const axios = getGeneratorAxios();
    queueGeneratorGetResponse(readyGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());
    axios.post.mockRejectedValueOnce({
      response: {
        status: 422,
        data: { detail: "total_chapters 必须大于 0" },
      },
    });

    const generator = createGenerator();
    await generator.startGeneration();

    const toast = getGeneratorToast();
    expect(toast).toHaveBeenCalledWith(
      "启动生成失败（HTTP 422）：total_chapters 必须大于 0：请求参数未通过校验，请检查生成配置。",
      "error",
      6000,
    );
    expect(generator.isGenerating.value).toBe(false);
    expect(
      generator.logs.value.some((log) =>
        log.message.includes("请求参数未通过校验"),
      ),
    ).toBe(true);
  });

  it("blocks startup locally when novel id is missing", async () => {
    const generator = createGenerator("");
    const result = await generator.startGeneration();

    expect(result).toBe(false);
    expect(getGeneratorAxios().post).not.toHaveBeenCalled();
    expect(generator.isGenerating.value).toBe(false);
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "缺少小说 ID，无法启动全书生成。",
      "warning",
      5000,
    );
  });

  it("blocks startup when generation readiness has blockers", async () => {
    queueGeneratorGetResponse(blockedGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());

    const generator = createGenerator();
    const result = await generator.startGeneration();

    expect(result).toBe(false);
    expect(getGeneratorAxios().post).toHaveBeenCalledTimes(1);
    expect(getGeneratorAxios().post).not.toHaveBeenCalledWith(
      "/generator/start",
      expect.anything(),
    );
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "生成前预检存在阻断项，请先处理起点发布合规或章节阻断问题。",
      "warning",
      6000,
    );
  });

  it("allows warning startup after user confirmation", async () => {
    window.confirm = vi.fn(() => true);
    queueGeneratorGetResponse(warningGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());
    queueGeneratorPostResponse({
      task_id: "task-warning",
      message: "任务已启动",
      generation_mode: "sequential",
    });

    const generator = createGenerator();
    const result = await generator.startGeneration();

    expect(result).toBe(true);
    expect(window.confirm).toHaveBeenCalledWith(
      expect.stringContaining("生成前预检未完全通过"),
    );
    expect(getGeneratorAxios().post).toHaveBeenCalledWith(
      "/generator/start",
      expect.objectContaining({ novel_id: "novel-1" }),
    );
  });

  it("starts segmented smoke run with executable run config", async () => {
    queueGeneratorGetResponse(readyGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());
    queueGeneratorPostResponse({
      task_id: "task-smoke",
      message: "任务已启动",
      generation_mode: "sequential",
    });

    const generator = createGenerator();
    const result = await generator.startSegmentedGeneration({
      type: "smoke",
      label: "按策略烟测",
      start_chapter: 1,
      end_chapter: 3,
      total_chapters: 3,
      checkpoint_interval: 1,
      sequential_generation: true,
      volumes: [],
      scale: "custom",
    });

    expect(result).toBe(true);
    expect(getGeneratorAxios().post).toHaveBeenCalledWith(
      "/generator/start",
      expect.objectContaining({
        novel_id: "novel-1",
        start_chapter: 1,
        total_chapters: 3,
        checkpoint_interval: 1,
        sequential_generation: true,
      }),
    );
  });

  it("refreshes readiness before starting segmented expansion", async () => {
    queueGeneratorGetResponse(blockedGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());

    const generator = createGenerator();
    generator.generationReadiness.value = readyGenerationReadiness();
    generator.providerPreflight.value = providerPreflightPass();

    const result = await generator.startSegmentedGeneration({
      type: "expanded_batch",
      label: "复盘扩大下一批",
      start_chapter: 4,
      end_chapter: 10,
      total_chapters: 10,
      checkpoint_interval: 2,
      sequential_generation: true,
      requires_readiness_gate: true,
    });

    expect(result).toBe(false);
    expect(getGeneratorAxios().get).toHaveBeenCalledWith(
      "/novels/novel-1/generation-readiness",
      {
        silent: true,
        params: {
          target_chapters: 67,
          chapter_length: 3000,
          long_serial_mode: false,
        },
      },
    );
    expect(getGeneratorAxios().post).toHaveBeenCalledTimes(1);
    expect(getGeneratorAxios().post).not.toHaveBeenCalledWith(
      "/generator/start",
      expect.anything(),
    );
  });

  it("cancels warning startup when user declines confirmation", async () => {
    window.confirm = vi.fn(() => false);
    queueGeneratorGetResponse(warningGenerationReadiness());
    queueGeneratorPostResponse(providerPreflightPass());

    const generator = createGenerator();
    const result = await generator.startGeneration();

    expect(result).toBe(false);
    expect(getGeneratorAxios().post).not.toHaveBeenCalledWith(
      "/generator/start",
      expect.anything(),
    );
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "已取消启动生成，请先处理预检提示项。",
      "warning",
      5000,
    );
  });

  it("blocks startup locally when generator config is invalid", async () => {
    const generator = createGenerator();
    generator.config.value = {
      ...generator.config.value,
      total_chapters: 0,
    };

    const result = await generator.startGeneration();

    expect(result).toBe(false);
    expect(getGeneratorAxios().post).not.toHaveBeenCalled();
    expect(generator.isGenerating.value).toBe(false);
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "生成配置无效：章节数需为 1-1000，单章字数需为 1000-10000，单章超时需为 60-3600 秒。",
      "warning",
      5000,
    );
  });

  it("blocks duplicate startup while a generation task is running", async () => {
    const generator = createGenerator();
    generator.isGenerating.value = true;

    const result = await generator.startGeneration();

    expect(result).toBe(false);
    expect(getGeneratorAxios().post).not.toHaveBeenCalled();
    expect(generator.isGenerating.value).toBe(true);
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "已有生成任务正在运行，请先等待完成或暂停/取消当前任务。",
      "warning",
      5000,
    );
  });

  it("shows actionable resume errors", async () => {
    const axios = getGeneratorAxios();
    axios.post.mockRejectedValueOnce({
      response: {
        status: 404,
        data: { detail: "checkpoint not found" },
      },
    });

    const generator = createGenerator();
    const result = await generator.resumeFromCheckpoint("missing-task");

    expect(result).toBeNull();
    expect(getGeneratorToast()).toHaveBeenCalledWith(
      "断点续传失败（HTTP 404）：checkpoint not found：目标任务或断点不存在，建议刷新后重试。",
      "error",
      6000,
    );
  });
});

function providerPreflightPass() {
  return {
    success: true,
    category: "ok",
    operator_message: "Provider 预检通过。",
    model: "test-model",
    latency_ms: 12,
  };
}

function readyGenerationReadiness() {
  return {
    summary: { local_status: "ready", needs_action: false },
    self_check: { status: "ready" },
    story_scale_health: { status: "ready" },
    publish_compliance: {
      status: "ready",
      blocker_count: 0,
      warning_count: 0,
      qidian_issue_count: 0,
    },
    actions: [],
    run_strategy: {
      executable_runs: [
        {
          type: "smoke",
          label: "按策略烟测",
          start_chapter: 1,
          end_chapter: 3,
          total_chapters: 3,
          checkpoint_interval: 1,
        },
      ],
    },
  };
}

function blockedGenerationReadiness() {
  return {
    ...readyGenerationReadiness(),
    summary: { local_status: "blocked", needs_action: true },
    publish_compliance: {
      status: "blocked",
      blocker_count: 1,
      warning_count: 0,
      qidian_issue_count: 1,
    },
  };
}

function warningGenerationReadiness() {
  return {
    ...readyGenerationReadiness(),
    summary: { local_status: "action_required", needs_action: true },
    self_check: {
      status: "action_required",
      missing_count: 1,
      invalid_count: 0,
      low_score_count: 1,
    },
    story_scale_health: {
      status: "due",
      check_type: "终局/收束体检",
    },
    publish_compliance: {
      status: "review",
      blocker_count: 0,
      warning_count: 2,
      qidian_issue_count: 1,
    },
  };
}
