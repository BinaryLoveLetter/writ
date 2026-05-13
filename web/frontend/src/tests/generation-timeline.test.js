import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import GenerationTimeline from "../components/GenerationTimeline.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import axios from "../utils/axios";

function mockPhaseOverview(phases = [], overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      success: true,
      data: {
        task_id: "test-task-1",
        status: "running",
        current_chapter: 3,
        total_chapters: 10,
        completed_chapters: 2,
        failed_chapters: 0,
        retry_count: 0,
        quality_score: null,
        error_summary: null,
        phases,
        ...overrides,
      },
    },
  });
}

describe("GenerationTimeline", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("显示六阶段时间线", async () => {
    mockPhaseOverview([
      { phase: "prepare_context", label: "准备上下文", status: "completed" },
      { phase: "generate", label: "AI 生成", status: "active" },
      { phase: "rule_audit", label: "规则审查", status: "pending" },
      { phase: "quality_check", label: "质量检查", status: "pending" },
      { phase: "postprocess", label: "后处理", status: "pending" },
      { phase: "save", label: "保存完成", status: "pending" },
    ]);

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    expect(axios.get).toHaveBeenCalledWith(
      "/generator/tasks/test-task-1/phase-overview",
    );
    await flushPromises();

    expect(wrapper.text()).toContain("准备上下文");
    expect(wrapper.text()).toContain("AI 生成");
    expect(wrapper.text()).toContain("规则审查");
    expect(wrapper.text()).toContain("质量检查");
    expect(wrapper.text()).toContain("后处理");
    expect(wrapper.text()).toContain("保存完成");
  });

  it("显示已完成阶段的标记", async () => {
    mockPhaseOverview([
      { phase: "prepare_context", label: "准备上下文", status: "completed" },
      { phase: "generate", label: "AI 生成", status: "completed" },
      { phase: "rule_audit", label: "规则审查", status: "active" },
      { phase: "quality_check", label: "质量检查", status: "pending" },
      { phase: "postprocess", label: "后处理", status: "pending" },
      { phase: "save", label: "保存完成", status: "pending" },
    ]);

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("已完成");
    expect(wrapper.text()).toContain("进行中");
    expect(wrapper.text()).toContain("等待中");
  });

  it("显示失败阶段和失败原因", async () => {
    mockPhaseOverview(
      [
        { phase: "prepare_context", label: "准备上下文", status: "completed" },
        { phase: "generate", label: "AI 生成", status: "failed" },
        { phase: "rule_audit", label: "规则审查", status: "pending" },
        { phase: "quality_check", label: "质量检查", status: "pending" },
        { phase: "postprocess", label: "后处理", status: "pending" },
        { phase: "save", label: "保存完成", status: "pending" },
      ],
      {
        error_summary: "AI生成失败: 连接超时",
      },
    );

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("失败");
    expect(wrapper.text()).toContain("连接超时");
  });

  it("质量检查阶段显示评分", async () => {
    mockPhaseOverview([
      { phase: "prepare_context", label: "准备上下文", status: "completed" },
      { phase: "generate", label: "AI 生成", status: "completed" },
      { phase: "rule_audit", label: "规则审查", status: "completed" },
      {
        phase: "quality_check",
        label: "质量检查",
        status: "completed",
        overall_score: 85,
      },
      { phase: "postprocess", label: "后处理", status: "completed" },
      { phase: "save", label: "保存完成", status: "completed" },
    ]);

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("85");
  });

  it("显示重试次数", async () => {
    mockPhaseOverview(
      [
        { phase: "prepare_context", label: "准备上下文", status: "completed" },
        { phase: "generate", label: "AI 生成", status: "completed" },
        { phase: "rule_audit", label: "规则审查", status: "completed" },
        { phase: "quality_check", label: "质量检查", status: "completed" },
        { phase: "postprocess", label: "后处理", status: "completed" },
        { phase: "save", label: "保存完成", status: "completed" },
      ],
      {
        retry_count: 2,
      },
    );

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("已重试 2 次");
  });

  it("不暴露敏感内容", async () => {
    mockPhaseOverview([
      { phase: "prepare_context", label: "准备上下文", status: "completed" },
      { phase: "generate", label: "AI 生成", status: "failed" },
      { phase: "rule_audit", label: "规则审查", status: "pending" },
      { phase: "quality_check", label: "质量检查", status: "pending" },
      { phase: "postprocess", label: "后处理", status: "pending" },
      { phase: "save", label: "保存完成", status: "pending" },
    ]);

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    const text = wrapper.text();
    expect(text).not.toContain("content");
    expect(text).not.toContain("prompt");
    expect(text).not.toContain("api_key");
    expect(/sk-[a-z]/.test(text)).toBe(false);
    expect(text).not.toContain("payload");
  });

  it("无 taskId 时显示占位", async () => {
    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("暂无生成数据");
  });

  it("API 失败时静默处理", async () => {
    axios.get.mockRejectedValueOnce(new Error("网络错误"));

    const wrapper = mount(GenerationTimeline, {
      props: { taskId: "test-task-1" },
    });

    await flushPromises();

    expect(wrapper.text()).toContain("暂无生成数据");
  });
});
