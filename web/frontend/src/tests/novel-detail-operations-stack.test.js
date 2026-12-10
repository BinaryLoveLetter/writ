import { shallowMount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import LongformRepairPlanPanel from "../components/LongformRepairPlanPanel.vue";
import NovelDetailOperationsStack from "../components/novel-detail/NovelDetailOperationsStack.vue";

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
