import { beforeEach, afterEach, vi } from "vitest";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";
import { useGenerator } from "../composables/useGenerator";
import { MockWebSocket, mockGeneratorBrowserApis } from "./generator-mocks";
import { showToast } from "../utils/toast";

export function setupGeneratorTestHarness() {
  const originalWebSocket = globalThis.WebSocket;

  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
    globalThis.WebSocket = MockWebSocket;
    mockGeneratorBrowserApis();
  });

  afterEach(() => {
    vi.useRealTimers();
    globalThis.WebSocket = originalWebSocket;
    vi.restoreAllMocks();
  });
}

export function createGenerator(novelId = "novel-1") {
  return useGenerator({ value: novelId });
}

export function queueGeneratorGetResponse(data) {
  axios.get.mockResolvedValueOnce({ data: { data } });
}

export function queueGeneratorPostResponse(data) {
  axios.post.mockResolvedValueOnce({ data: { data } });
}

export function getGeneratorAxios() {
  return axios;
}

export function getGeneratorToast() {
  return showToast;
}
