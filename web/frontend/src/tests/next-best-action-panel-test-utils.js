import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import NextBestActionPanel from "../components/NextBestActionPanel.vue";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetNextBestActionMocks() {
  vi.clearAllMocks();
}

export function queueNextBestActions(overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        llm_calls: false,
        actions: [
          {
            type: "publish_blockers",
            priority: "high",
            label: "修复发布阻断项",
            description: "发布检查仍有 1 个阻断项。",
            llm_calls: false,
          },
          {
            type: "continue_generation",
            priority: "medium",
            label: "继续生成章节",
            description: "还剩 2 章。",
            llm_calls: true,
          },
          {
            type: "chapter_intervention",
            priority: "medium",
            label: "扩写短章节",
            description: "第 1 章低于目标字数。",
            chapter_number: 1,
            llm_calls: false,
          },
        ],
        ...overrides,
      },
    },
  });
}

export function flushNextBestActionPromises() {
  return flushPromises();
}

export async function mountNextBestActionPanel(props = { novelId: "novel-1" }) {
  const wrapper = mount(NextBestActionPanel, { props });
  await flushNextBestActionPromises();
  return wrapper;
}

export async function mountNextBestActionAfterLoad(
  props = { novelId: "novel-1" },
) {
  queueNextBestActions();
  return mountNextBestActionPanel(props);
}
