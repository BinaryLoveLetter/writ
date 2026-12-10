import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountNextBestActionAfterLoad,
  resetNextBestActionMocks,
} from "./next-best-action-panel-test-utils";

describe("NextBestActionPanel", () => {
  beforeEach(() => {
    resetNextBestActionMocks();
  });

  it("loads and renders next best actions", async () => {
    const wrapper = await mountNextBestActionAfterLoad();

    expect(axios.get).toHaveBeenCalledWith("/novels/novel-1/next-actions");
    expect(wrapper.text()).toContain("下一步创作动作");
    expect(wrapper.text()).toContain("修复发布阻断项");
    expect(wrapper.text()).toContain("继续生成章节");
    expect(wrapper.text()).toContain("会调用 LLM");
  });
});
