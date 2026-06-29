import { vi } from "vitest";
import { useBatchGeneration } from "../composables/useBatchGeneration";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  delete: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetBatchGenerationComposableMocks() {
  vi.useFakeTimers();
  vi.clearAllMocks();
}

export function restoreBatchGenerationComposableMocks() {
  vi.useRealTimers();
  vi.restoreAllMocks();
}

export function createBatchGenerationComposable() {
  return useBatchGeneration();
}

export function queueBatchComposableGetResponse(data) {
  axios.get.mockResolvedValueOnce({ data: { data } });
}

export function queueBatchComposablePostResponse(data) {
  axios.post.mockResolvedValueOnce({ data: { data } });
}

export function queueBatchComposableDeleteResponse(data) {
  axios.delete.mockResolvedValueOnce({ data: { data } });
}
