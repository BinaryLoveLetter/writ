import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import GenerationTaskCenter from "../components/GenerationTaskCenter.vue";
import {
  mockEmptyTimeRangeTaskEvents,
  mockEmptyTaskCenterRefresh,
  mockFilteredRevisionTaskEvents,
  mockInitialLoad,
  mockOlderGenerationTaskEventPage,
  mockRevisionBatchTaskDetail,
  mockTaskActionSuccess,
  mockTaskCenterRefresh,
  mockTaskEvents,
} from "./task-center-mocks";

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

export function resetTaskCenterMocks() {
  vi.clearAllMocks();
}

export function flushTaskCenterPromises() {
  return flushPromises();
}

export function queueTaskCenterInitialLoad(options = {}) {
  mockInitialLoad(options);
}

export function queueTaskActionSuccess() {
  mockTaskActionSuccess();
}

export function queueTaskCenterRefresh(options = {}) {
  mockTaskCenterRefresh(options);
}

export function queueEmptyTaskCenterRefresh() {
  mockEmptyTaskCenterRefresh();
}

export function queueTaskEvents(payload) {
  mockTaskEvents(payload);
}

export function queueRevisionBatchTaskDetail(payload) {
  mockRevisionBatchTaskDetail(payload);
}

export function queueFilteredRevisionTaskEvents() {
  mockFilteredRevisionTaskEvents();
}

export function queueOlderGenerationTaskEventPage() {
  mockOlderGenerationTaskEventPage();
}

export function queueEmptyTimeRangeTaskEvents() {
  mockEmptyTimeRangeTaskEvents();
}

export async function mountTaskCenter(props = { novelId: "novel-1" }) {
  const wrapper = mount(GenerationTaskCenter, { props });
  await flushTaskCenterPromises();
  return wrapper;
}

export async function mountTaskCenterAfterInitialLoad(options = {}) {
  queueTaskCenterInitialLoad(options.initialLoad);
  return mountTaskCenter(options.props);
}
