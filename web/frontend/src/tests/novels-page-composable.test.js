import { flushPromises, mount } from "@vue/test-utils";
import { defineComponent } from "vue";
import { describe, expect, it, vi } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useNovelsPage } from "../composables/useNovelsPage";
import { usePresetStore } from "../stores/preset";

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

function mountNovelsPageComposable(router = { push: vi.fn() }) {
  let page;
  const wrapper = mount(
    defineComponent({
      setup() {
        page = useNovelsPage(router);
        return () => null;
      },
    }),
  );

  return { page, router, wrapper };
}

describe("useNovelsPage", () => {
  setupPiniaStoreTest();

  it("loads novels on mount and exposes preset genre labels", async () => {
    queueStoreGetResponse([{ id: "novel-1", title: "星河旧梦" }]);
    const presetStore = usePresetStore();
    presetStore.genres = {
      xuanhuan: { label: "玄幻" },
      mystery: { label: "悬疑" },
    };

    const { page } = mountNovelsPageComposable();
    await flushPromises();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/novels/");
    expect(page.novels.value).toEqual([{ id: "novel-1", title: "星河旧梦" }]);
    expect(page.presetGenres.value).toEqual([
      { value: "xuanhuan", label: "玄幻" },
      { value: "mystery", label: "悬疑" },
    ]);
  });

  it("routes to the selected novel detail page", async () => {
    queueStoreGetResponse([]);
    const router = { push: vi.fn() };
    const { page } = mountNovelsPageComposable(router);
    await flushPromises();

    page.viewNovel({ id: "novel-2" });

    expect(router.push).toHaveBeenCalledWith("/novels/novel-2");
  });
});
