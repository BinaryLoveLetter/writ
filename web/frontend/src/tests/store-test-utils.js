import { beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

import axios from "../utils/axios";

export function setupPiniaStoreTest() {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });
}

export function queueStoreGetResponse(data) {
  axios.get.mockResolvedValueOnce({ data: { data } });
}

export function queueStoreGetError(error) {
  axios.get.mockRejectedValueOnce(error);
}

export function queueStorePostResponse(data) {
  axios.post.mockResolvedValueOnce({ data });
}

export function queueStoreDeleteResponse(data = {}) {
  axios.delete.mockResolvedValueOnce(data);
}

export function getStoreAxios() {
  return axios;
}
