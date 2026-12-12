import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent } from "vue";
import { describe, expect, it, vi } from "vitest";
import { setupPiniaStoreTest, getStoreAxios } from "./store-test-utils";
import { useCustomApiPage } from "../composables/useCustomApiPage";

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

function mountCustomApiPageComposable() {
  let page;
  const wrapper = mount(
    defineComponent({
      setup() {
        page = useCustomApiPage();
        return () => null;
      },
    }),
  );

  return { page, wrapper };
}

function queueInitialLoads({
  providers = [],
  config = {},
  parallelInfo = {},
} = {}) {
  const axios = getStoreAxios();
  axios.get
    .mockResolvedValueOnce({ data: { data: providers } })
    .mockResolvedValueOnce({ data: { success: true, data: config } })
    .mockResolvedValueOnce({ data: { success: true, data: parallelInfo } });
}

describe("useCustomApiPage", () => {
  setupPiniaStoreTest();

  it("loads provider state, config and parallel info on mount", async () => {
    queueInitialLoads({
      providers: [{ name: "DeepSeek", url: "https://api.deepseek.com/v1" }],
      config: {
        base_url: "https://api.example.test/v1",
        model: "model-a",
        api_key: "server-key-should-not-leak",
      },
      parallelInfo: {
        enabled: true,
        writing_keys: 2,
        writing_throughput: 20,
        cost_report: null,
      },
    });

    const { page } = mountCustomApiPageComposable();
    await flushPromises();

    expect(page.providers.value).toEqual([
      { name: "DeepSeek", url: "https://api.deepseek.com/v1" },
    ]);
    expect(page.config.value).toEqual({
      base_url: "https://api.example.test/v1",
      api_key: "",
      model: "model-a",
    });
    expect(page.parallelInfo.value).toMatchObject({
      enabled: true,
      writing_keys: 2,
      writing_throughput: 20,
    });
  });

  it("keeps local form and slot updates behind page actions", async () => {
    queueInitialLoads();

    const { page } = mountCustomApiPageComposable();
    await flushPromises();

    page.config.value.api_key = "local-key";
    page.quickFill({
      name: "DeepSeek",
      url: "https://api.deepseek.com/v1",
    });

    expect(page.config.value).toEqual({
      base_url: "https://api.deepseek.com/v1",
      api_key: "local-key",
      model: "deepseek-chat",
    });
    expect(page.detectedProvider.value).toBe("deepseek");

    page.addSlot();
    page.slotList.value[1].provider = "moonshot";
    page.onProviderChange(1);

    expect(page.slotList.value).toHaveLength(2);
    expect(page.slotList.value[1]).toMatchObject({
      provider: "moonshot",
      model: "moonshot-v1-8k",
      base_url: "https://api.moonshot.cn/v1",
    });
  });
});
