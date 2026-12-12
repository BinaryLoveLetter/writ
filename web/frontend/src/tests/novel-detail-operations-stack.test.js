import { shallowMount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import LongformRepairPlanPanel from "../components/LongformRepairPlanPanel.vue";
import CreationJourneyPanel from "../components/creation-journey/CreationJourneyPanel.vue";
import NovelDetailOperationsStack from "../components/novel-detail/NovelDetailOperationsStack.vue";

const routerPush = vi.hoisted(() => vi.fn());

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: routerPush }),
}));

describe("NovelDetailOperationsStack", () => {
  it("mounts the longform repair plan panel and forwards chapter opens", async () => {
    const wrapper = shallowMount(NovelDetailOperationsStack, {
      props: { novelId: "novel-1" },
    });

    const repairPanel = wrapper.findComponent(LongformRepairPlanPanel);
    expect(repairPanel.exists()).toBe(true);

    repairPanel.vm.$emit("open-chapter-number", 41);
    await wrapper.vm.$nextTick();

    expect(wrapper.emitted("open-chapter-number")).toEqual([[41]]);
  });
});

describe("CreationJourneyPanel actions", () => {
  it("routes the first character step to the characters page", async () => {
    routerPush.mockClear();
    const wrapper = shallowMount(NovelDetailOperationsStack, {
      props: { novelId: "novel-1" },
    });

    wrapper.findComponent(CreationJourneyPanel).vm.$emit("run-action", {
      event: "open-characters",
      label: "准备人物与关系",
    });
    await wrapper.vm.$nextTick();

    expect(routerPush).toHaveBeenCalledWith({
      path: "/characters",
      query: { novel_id: "novel-1" },
    });
    expect(wrapper.emitted("open-generator")).toBeUndefined();
  });
});
