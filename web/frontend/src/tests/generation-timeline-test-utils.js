import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import GenerationTimeline from "../components/GenerationTimeline.vue";
import { mockPhaseOverview } from "./generation-timeline-mocks";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

export const axios = mockAxios;

export function resetGenerationTimelineMocks() {
  vi.clearAllMocks();
}

export function queuePhaseOverview(phases = [], overrides = {}) {
  mockPhaseOverview(phases, overrides);
}

export function queuePhaseOverviewFailure(error = new Error("网络错误")) {
  axios.get.mockRejectedValueOnce(error);
}

export function flushGenerationTimelinePromises() {
  return flushPromises();
}

export async function mountGenerationTimeline(
  props = { taskId: "test-task-1" },
) {
  const wrapper = mount(GenerationTimeline, { props });
  await flushGenerationTimelinePromises();
  return wrapper;
}
