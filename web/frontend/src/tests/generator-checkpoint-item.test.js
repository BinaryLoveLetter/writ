import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import GenerationCheckpointItem from "../components/full-novel-generator/GenerationCheckpointItem.vue";

describe("GenerationCheckpointItem", () => {
  it("shows enough checkpoint details before resume", () => {
    const wrapper = mount(GenerationCheckpointItem, {
      props: {
        checkpoint: {
          task_id: "task-1",
          completed_chapters: 12,
          total_chapters: 20,
          failed_chapters: 2,
          chapter_length: 3000,
          sequential_generation: true,
          saved_at: "2026-06-19T04:00:00Z",
        },
        formatCheckpointTime: () => "2026/6/19 12:00:00",
      },
    });

    expect(wrapper.text()).toContain("任务 task-1");
    expect(wrapper.text()).toContain("已完成 12 / 20 章");
    expect(wrapper.text()).toContain("下一章：第 13 章");
    expect(wrapper.text()).toContain("进度：60%");
    expect(wrapper.text()).toContain("失败：2 章");
    expect(wrapper.text()).toContain("单章：3000 字");
    expect(wrapper.text()).toContain("模式：顺序");
  });

  it("keeps resume payload as the checkpoint task id", async () => {
    const wrapper = mount(GenerationCheckpointItem, {
      props: {
        checkpoint: {
          task_id: "task-resume",
          completed_chapters: 1,
          total_chapters: 5,
        },
        formatCheckpointTime: () => "",
      },
    });

    await wrapper.get("button").trigger("click");

    expect(wrapper.emitted("resume")).toEqual([["task-resume"]]);
  });
});
