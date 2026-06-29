import { describe, expect, it } from "vitest";
import { getStoreAxios, setupPiniaStoreTest } from "./store-test-utils";
import { useApiConfigStore } from "../stores/apiConfig";

describe("apiConfig store", () => {
  setupPiniaStoreTest();

  it("loads provider lists from wrapped responses", async () => {
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({
      data: {
        data: [{ name: "DeepSeek", url: "https://api.deepseek.com/v1" }],
      },
    });

    const store = useApiConfigStore();
    await store.fetchProviders();

    expect(store.providers).toEqual([
      { name: "DeepSeek", url: "https://api.deepseek.com/v1" },
    ]);
    expect(store.loading).toBe(false);
  });

  it("returns normalized connection test success and structured failure", async () => {
    const axios = getStoreAxios();
    const store = useApiConfigStore();

    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          message: "连接成功",
          provider: "deepseek",
        },
      },
    });

    await expect(
      store.testConnection({
        api_key: "local-key",
        base_url: "https://api.example.test/v1",
      }),
    ).resolves.toEqual({
      message: "连接成功",
      provider: "deepseek",
      success: true,
    });

    axios.post.mockRejectedValueOnce({
      response: {
        data: {
          detail: {
            message: "认证失败",
            provider: "custom",
          },
        },
      },
    });

    await expect(store.testConnection({})).resolves.toEqual({
      success: false,
      message: "认证失败",
      provider: "custom",
    });
  });

  it("returns normalized save config results", async () => {
    const axios = getStoreAxios();
    axios.post.mockResolvedValueOnce({
      data: {
        success: true,
        data: { message: "保存成功" },
      },
    });

    const store = useApiConfigStore();

    await expect(
      store.saveConfig({
        api_key: "local-key",
        base_url: "https://api.example.test/v1",
        model: "model-a",
      }),
    ).resolves.toEqual({
      message: "保存成功",
      success: true,
    });
  });
});
