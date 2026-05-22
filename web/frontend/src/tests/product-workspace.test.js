import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import ProductWorkspace from "../components/ProductWorkspace.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

describe("ProductWorkspace", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  function mockWorkspaceLoad() {
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            items: [
              {
                task_id: "task-1",
                task_type: "generation",
                novel_id: "novel-1",
                status: "paused",
                is_terminal: false,
              },
              {
                task_id: "rev-batch-1",
                task_type: "low_score_revision_batch",
                novel_id: "novel-1",
                status: "completed_with_issues",
                is_terminal: true,
              },
            ],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: [
            {
              task_id: "task-1",
              novel_id: "novel-1",
              completed_chapters: 3,
              total_chapters: 8,
            },
          ],
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            health: {
              level: "error",
              label: "需要处理",
              message: "后台任务或发布门槛存在阻断项",
            },
            summary: {
              task_health_level: "error",
              readiness_status: "blocked",
              semantic_status: "degraded",
              narrative_context_status: "blocked",
              narrative_go_no_go_saved: true,
              narrative_shadow_prompt_audit_saved: true,
              manual_action_count: 4,
            },
            manual_actions: [
              { code: "inspect_background_tasks", severity: "error" },
              { code: "review_publish_readiness", severity: "warning" },
              {
                code: "repair_semantic_retrieval_dependencies",
                severity: "warning",
              },
              {
                code: "review_narrative_context_readiness",
                severity: "warning",
              },
            ],
            content_included: false,
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            passed: false,
            score: 76,
            summary: {
              blockers: 1,
              warnings: 2,
            },
          },
        },
      });
  }

  it("loads workspace task, checkpoint, and readiness summaries", async () => {
    mockWorkspaceLoad();

    const wrapper = mount(ProductWorkspace, {
      props: {
        novels: [
          {
            id: "novel-1",
            title: "测试小说",
            genre: "玄幻",
            chapter_count: 3,
            total_words: 12000,
          },
        ],
      },
    });
    await flushPromises();

    expect(axios.get).toHaveBeenNthCalledWith(1, "/generator/task-snapshots", {
      silent: true,
    });
    expect(axios.get).toHaveBeenNthCalledWith(2, "/generator/checkpoints", {
      silent: true,
    });
    expect(axios.get).toHaveBeenNthCalledWith(
      3,
      "/generator/operations-summary?novel_id=novel-1",
      { silent: true },
    );
    expect(axios.get).toHaveBeenNthCalledWith(
      4,
      "/novels/novel-1/publish-readiness",
      { silent: true },
    );
    expect(wrapper.get('[data-testid="workspace-readiness"]').text()).toContain(
      "76",
    );
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("需要处理");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("异常");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("阻断");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("降级");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("阻断");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("已存");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("Shadow");
    expect(
      wrapper.get('[data-testid="workspace-operations-summary"]').text(),
    ).toContain("4");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("叙事上下文");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("处理任务");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("查看发布");
    expect(
      wrapper.get('[data-testid="workspace-operation-actions"]').text(),
    ).toContain("修复语义检索");
    expect(wrapper.text()).toContain("1.2 万字");
    expect(wrapper.text()).toContain("恢复断点");
    expect(wrapper.text()).toContain("异常");
  });

  it("emits workspace actions with the selected novel id", async () => {
    mockWorkspaceLoad();

    const wrapper = mount(ProductWorkspace, {
      props: {
        novels: [{ id: "novel-1", title: "测试小说", genre: "玄幻" }],
      },
    });
    await flushPromises();

    await wrapper.get('[data-testid="workspace-open-novel"]').trigger("click");
    await wrapper.get('[data-testid="workspace-open-editor"]').trigger("click");
    await wrapper
      .get('[data-testid="workspace-start-generation"]')
      .trigger("click");

    expect(wrapper.emitted("open-novel")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-editor")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("start-generation")).toEqual([["novel-1"]]);
  });

  it("emits targeted operation actions from the workspace summary", async () => {
    mockWorkspaceLoad();

    const wrapper = mount(ProductWorkspace, {
      props: {
        novels: [{ id: "novel-1", title: "娴嬭瘯灏忚", genre: "鐜勫够" }],
      },
    });
    await flushPromises();

    const buttons = wrapper.findAll(".operation-action");
    expect(buttons).toHaveLength(4);
    await buttons[0].trigger("click");
    await buttons[1].trigger("click");
    await buttons[2].trigger("click");
    await buttons[3].trigger("click");

    expect(wrapper.emitted("open-tasks")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-readiness")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-references")).toEqual([["novel-1"]]);
    expect(wrapper.emitted("open-narrative")).toEqual([["novel-1"]]);
  });

  it("refreshes operations actions when the selected novel changes", async () => {
    mockWorkspaceLoad();
    axios.get
      .mockResolvedValueOnce({ data: { data: { items: [] } } })
      .mockResolvedValueOnce({ data: { data: [] } })
      .mockResolvedValueOnce({
        data: {
          data: {
            health: {
              level: "warning",
              label: "Needs review",
              message: "Publish readiness needs review",
            },
            summary: {
              task_health_level: "ok",
              readiness_status: "warning",
              semantic_status: "ready",
              manual_action_count: 1,
            },
            manual_actions: [
              { code: "review_publish_readiness", severity: "warning" },
            ],
            content_included: false,
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            passed: false,
            score: 88,
            summary: { blockers: 0, warnings: 1 },
          },
        },
      });

    const wrapper = mount(ProductWorkspace, {
      props: {
        novels: [
          { id: "novel-1", title: "Novel One", genre: "Fantasy" },
          { id: "novel-2", title: "Novel Two", genre: "Urban" },
        ],
      },
    });
    await flushPromises();

    await wrapper
      .get('[data-testid="workspace-novel-select"]')
      .setValue("novel-2");
    await flushPromises();

    expect(axios.get).toHaveBeenNthCalledWith(
      7,
      "/generator/operations-summary?novel_id=novel-2",
      { silent: true },
    );
    expect(axios.get).toHaveBeenNthCalledWith(
      8,
      "/novels/novel-2/publish-readiness",
      { silent: true },
    );
    const buttons = wrapper.findAll(".operation-action");
    expect(buttons).toHaveLength(1);
    await buttons[0].trigger("click");
    expect(wrapper.emitted("open-readiness")).toEqual([["novel-2"]]);
  });
});
