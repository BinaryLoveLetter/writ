import { describe, expect, it } from "vitest";
import { mountConfig } from "./generator-config-mount";

describe("GeneratorConfig estimates", () => {
  it("renders estimate summary", () => {
    const wrapper = mountConfig();

    expect(wrapper.text()).toContain("规模：20万短故事");
    expect(wrapper.text()).toContain("预估总字数：20.1万字");
    expect(wrapper.text()).toContain("预计耗时：约2小时");
    expect(wrapper.text()).toContain("预估成本：¥12.50");
  });
});
