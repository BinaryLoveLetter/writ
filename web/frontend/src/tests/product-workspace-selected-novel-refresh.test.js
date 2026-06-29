import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushProductWorkspacePromises,
  mountProductWorkspace,
  queueWorkspaceLoad,
  queueWorkspaceRefreshForNovelTwo,
  resetProductWorkspaceMocks,
} from "./product-workspace-test-utils";

describe("ProductWorkspace selected novel refresh", () => {
  beforeEach(() => {
    resetProductWorkspaceMocks();
  });

  it("refreshes operations actions when the selected novel changes", async () => {
    queueWorkspaceLoad();
    queueWorkspaceRefreshForNovelTwo();

    const wrapper = await mountProductWorkspace({
      novels: [
        { id: "novel-1", title: "Novel One", genre: "Fantasy" },
        { id: "novel-2", title: "Novel Two", genre: "Urban" },
      ],
    });

    await wrapper
      .get('[data-testid="workspace-novel-select"]')
      .setValue("novel-2");
    await flushProductWorkspacePromises();

    expect(axios.get).toHaveBeenNthCalledWith(
      7,
      "/generator/operations-summary?novel_id=novel-2",
      { silent: true },
    );
    expect(axios.get).toHaveBeenNthCalledWith(
      8,
      "/novels/novel-2/publish-readiness",
      { silent: true },
    );
    const buttons = wrapper.findAll(".operation-action");
    expect(buttons).toHaveLength(1);
    await buttons[0].trigger("click");
    expect(wrapper.emitted("open-readiness")).toEqual([["novel-2"]]);
  });
});
