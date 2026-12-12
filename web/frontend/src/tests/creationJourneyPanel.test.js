import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import CreationJourneyPanel from "../components/creation-journey/CreationJourneyPanel.vue";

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
    axios.post.mockResolvedValue({
      data: {
        success: true,
        data: {
          summary: {
            characters_created: 3,
            volumes_created: 1,
            chapter_outlines_created: 2,
          },
        },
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

    expect(axios.post).toHaveBeenCalledWith("/generator/story-blueprint", {
      novel_id: "novel-1",
      confirm_llm: true,
      max_chapter_outlines: 20,
    });
    expect(wrapper.emitted("ai-prepared")).toHaveLength(1);
  });
});
