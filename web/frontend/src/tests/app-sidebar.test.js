import { mount, RouterLinkStub } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import AppSidebar from "../components/app/AppSidebar.vue";

function mountSidebar(props = {}) {
  return mount(AppSidebar, {
    props: {
      open: false,
      isAdmin: false,
      isDark: true,
      showBackBtn: false,
      ...props,
    },
    global: {
      stubs: {
        RouterLink: RouterLinkStub,
      },
    },
  });
}

describe("AppSidebar", () => {
  it("renders public navigation and hides admin entries for normal users", () => {
    const wrapper = mountSidebar();

    expect(wrapper.text()).toContain("书阁");
    expect(wrapper.text()).toContain("书卷");
    expect(wrapper.text()).toContain("典籍");
    expect(wrapper.text()).toContain("砚台");
    expect(wrapper.text()).toContain("指南");
    expect(wrapper.find("#api-config-link").exists()).toBe(false);
    expect(wrapper.find("#database-link").exists()).toBe(false);
  });

  it("shows admin navigation entries when admin mode is enabled", () => {
    const wrapper = mountSidebar({ isAdmin: true });

    expect(wrapper.find("#api-config-link").exists()).toBe(true);
    expect(wrapper.find("#database-link").exists()).toBe(true);
  });

  it("emits sidebar actions for theme toggle and back navigation", async () => {
    const wrapper = mountSidebar({ showBackBtn: true, isDark: false });

    await wrapper.get(".btn-theme").trigger("click");
    await wrapper.get(".btn-back").trigger("click");

    expect(wrapper.emitted("toggle-theme")).toHaveLength(1);
    expect(wrapper.emitted("back")).toHaveLength(1);
  });
});
