import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import LlmControlPanel from "../components/LlmControlPanel.vue";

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

export function resetLlmControlMocks() {
  vi.clearAllMocks();
}

export function llmControlReportPayload(overrides = {}) {
  return {
    llm_calls: false,
    secret_values_exposed: false,
    routing: {
      writing_model: "openai/MiniMax-M2.7",
      monitoring_model: "openai/MiniMax-M2.7",
      is_dual_model: false,
      api_key_configured: true,
      base_url_configured: true,
    },
    usage: {
      writing_calls: 2,
      monitoring_calls: 4,
      total_calls: 6,
    },
    budget: {
      remaining_chapters: 8,
      estimated_remaining_words: 24000,
      estimated_total_tokens: 62000,
      estimated_total_calls: 24,
      recommended_drill_profile: "medium",
    },
    drill: {
      recommended_profile: "medium",
      guards: {
        max_chapters_without_allow_large: 30,
      },
    },
    warnings: ["Run a short live drill before full generation."],
    ...overrides,
  };
}

export function queueLlmControlReport(payload = llmControlReportPayload()) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function flushLlmControlPromises() {
  return flushPromises();
}

export async function mountLlmControlPanel(props = { novelId: "novel-1" }) {
  const wrapper = mount(LlmControlPanel, { props });
  await flushLlmControlPromises();
  return wrapper;
}

export async function mountLlmControlAfterLoad(props = { novelId: "novel-1" }) {
  queueLlmControlReport();
  return mountLlmControlPanel(props);
}
