import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import LongformRepairPlanPanel from "../components/LongformRepairPlanPanel.vue";
import {
  longformRepairExecutionQueuePayload,
  longformRepairPlanPayload,
  longformRunAdvancePayload,
  longformRunListPayload,
  longformRunReconcilePayload,
  longformRunStatusPayload,
} from "./longform-repair-plan-payloads";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetLongformRepairPlanMocks() {
  vi.clearAllMocks();
}

export function queueLongformRepairPlan(payload = longformRepairPlanPayload()) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueLongformRepairExecutionQueue(
  payload = longformRepairExecutionQueuePayload(),
) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueLongformRunList(payload = longformRunListPayload()) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueLongformRunStatus(payload = longformRunStatusPayload()) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueGenerationReadiness(overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        summary: {
          local_status: "review",
        },
        ...overrides,
      },
    },
  });
}

export function queueLongformRunCreate(overrides = {}) {
  axios.post.mockResolvedValueOnce({
    data: {
      data: {
        run_id: "run-new",
        novel_id: "novel-1",
        status: "pending",
        phase: "created",
        target_chapters: 5000,
        chapter_length: 2000,
        long_serial_mode: true,
        latest_batch_id: "",
        latest_repair_required: false,
        llm_calls: false,
        content_included: false,
        ...overrides,
      },
    },
  });
}

export function queueLongformRunAdvance(payload = longformRunAdvancePayload()) {
  axios.post.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueLongformRunReconcile(
  payload = longformRunReconcilePayload(),
) {
  axios.post.mockResolvedValueOnce({
    data: {
      data: payload,
    },
  });
}

export function queueLongformRepairExecutionResult(overrides = {}) {
  axios.post.mockResolvedValueOnce({
    data: {
      data: {
        novel_id: "novel-1",
        dry_run: false,
        llm_calls: false,
        content_included: false,
        summary: {
          executed_count: 2,
          completed_count: 2,
          scheduled_count: 0,
          failed_count: 0,
          ...overrides.summary,
        },
        executed_steps: overrides.executed_steps || [],
        ...overrides,
      },
    },
  });
}

export function flushLongformRepairPlanPromises() {
  return flushPromises();
}

export async function mountLongformRepairPlanPanel(
  props = { novelId: "novel-1" },
) {
  const wrapper = mount(LongformRepairPlanPanel, { props });
  await flushLongformRepairPlanPromises();
  return wrapper;
}

export async function mountLongformRepairPlanAfterLoad(
  props = { novelId: "novel-1" },
  payload = longformRepairPlanPayload(),
) {
  queueLongformRepairPlan(payload);
  queueLongformRepairExecutionQueue();
  queueLongformRunList();
  queueLongformRunStatus();
  return mountLongformRepairPlanPanel(props);
}
