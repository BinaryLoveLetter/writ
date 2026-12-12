import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import CreationJourneyPanel from "../components/creation-journey/CreationJourneyPanel.vue";
import StoryBlueprintPreview from "../components/creation-journey/StoryBlueprintPreview.vue";

const axios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));
const showToast = vi.hoisted(() => vi.fn());

vi.mock("../utils/axios", () => ({ default: axios }));
vi.mock("../utils/toast", () => ({ showToast }));

function workflowResponse() {
  return {
    data: {
      success: true,
      data: {
        novel_id: "novel-1",
        primary_action: {
          label: "准备人物与关系",
          event: "open-characters",
        },
        steps: [
          {
            key: "characters",
            label: "准备人物与关系",
            status: "pending",
            derived_status: "pending",
            event: "open-characters",
          },
        ],
      },
    },
  };
}

describe("CreationJourneyPanel AI preparation", () => {
  it("asks the backend to fill missing characters, volumes and outlines", async () => {
    axios.get.mockResolvedValue(workflowResponse());
    axios.post
      .mockResolvedValueOnce({
        data: {
          success: true,
          data: {
            preview_only: true,
            blueprint: {
              worldview: { summary: "世界观梳理" },
              characters: [{ name: "林远", role: "protagonist" }],
              volumes: [],
              story_arcs: [],
              chapter_outlines: [],
            },
            summary: {
              characters_proposed: 1,
              volumes_proposed: 0,
              chapter_outlines_proposed: 0,
            },
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          success: true,
          data: { applied: true },
        },
      });

    const wrapper = mount(CreationJourneyPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper
      .get('[data-testid="creation-journey-ai-prepare"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenNthCalledWith(
      1,
      "/generator/story-blueprint/preview",
      {
        novel_id: "novel-1",
        confirm_llm: true,
        max_chapter_outlines: 20,
      },
      {
        timeout: 300000,
        silent: true,
      },
    );
    const preview = wrapper.findComponent(StoryBlueprintPreview);
    expect(preview.exists()).toBe(true);

    preview.vm.$emit("apply");
    await flushPromises();

    expect(axios.post).toHaveBeenNthCalledWith(
      2,
      "/generator/story-blueprint/apply",
      {
        novel_id: "novel-1",
        blueprint: {
          worldview: { summary: "世界观梳理" },
          characters: [{ name: "林远", role: "protagonist" }],
          volumes: [],
          story_arcs: [],
          chapter_outlines: [],
        },
        confirm_apply: true,
      },
      {
        timeout: 300000,
        silent: true,
      },
    );
    expect(wrapper.emitted("ai-prepared")).toHaveLength(1);
  });
});
