import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetError,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useAuthStore } from "../stores/auth";

describe("Auth Store", () => {
  setupPiniaStoreTest();

  it("initializes with locked-down default status", () => {
    const store = useAuthStore();

    expect(store.status).toEqual({
      auth_required: true,
      authenticated: false,
      is_admin: false,
    });
    expect(store.loaded).toBe(false);
    expect(store.isAdmin).toBe(false);
  });

  it("fetches wrapped auth status with silent requests", async () => {
    const status = {
      auth_required: true,
      authenticated: true,
      is_admin: true,
    };
    queueStoreGetResponse(status);

    const store = useAuthStore();
    const result = await store.fetchStatus();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/auth/status", { silent: true });
    expect(result).toEqual(status);
    expect(store.status).toEqual(status);
    expect(store.loaded).toBe(true);
    expect(store.isAdmin).toBe(true);
  });

  it("fetches flat auth status responses", async () => {
    const status = {
      auth_required: false,
      authenticated: false,
      is_admin: false,
    };
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: status });

    const store = useAuthStore();
    const result = await store.fetchStatus();

    expect(result).toEqual(status);
    expect(store.status).toEqual(status);
    expect(store.loaded).toBe(true);
  });

  it("marks status as loaded when fetch fails", async () => {
    queueStoreGetError(new Error("auth unavailable"));

    const store = useAuthStore();
    await expect(store.fetchStatus()).rejects.toThrow("auth unavailable");

    expect(store.loaded).toBe(true);
    expect(store.status).toEqual({
      auth_required: true,
      authenticated: false,
      is_admin: false,
    });
  });
});
