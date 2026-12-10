import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import EditorAiPanel from "../components/editor/EditorAiPanel.vue";
import panelSource from "../components/editor/EditorAiPanel.vue?raw";

let wrapper;
let style;
const originalViewport = {
  width: window.innerWidth,
  height: window.innerHeight,
};

describe("手机编辑器参考设置的滚动容器", () => {
  afterEach(() => {
    wrapper?.unmount();
    style?.remove();
    window.happyDOM.setViewport(originalViewport);
  });

  it.each([
    [390, 844, "auto"],
    [1440, 900, "fit-content"],
  ])(
    "在%s×%s尺寸采用%s高度策略，不让手机继承桌面内容高度",
    (width, height, expectedHeight) => {
      window.happyDOM.setViewport({ width, height });
      style = document.createElement("style");
      style.textContent = panelSource.match(
        /<style scoped>([\s\S]*?)<\/style>/,
      )[1];
      document.head.appendChild(style);
      wrapper = mount(EditorAiPanel, {
        attachTo: document.body,
        props: {
          aiTab: "actions",
          mobileTab: "ai",
          contextLabels: {},
          expandedSections: {},
          showRefSelector: true,
        },
      });

      const computedStyle = window.getComputedStyle(wrapper.element);
      expect(computedStyle.height).toBe(expectedHeight);
      if (width <= 1200) {
        expect(computedStyle.position).toBe("fixed");
        expect(computedStyle.top).toBe("0px");
        expect(computedStyle.bottom).toBe("60px");
        expect(computedStyle.overflowY).toBe("auto");
      }
    },
  );
});
