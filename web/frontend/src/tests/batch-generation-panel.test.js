import { describe, it, expect, beforeEach, afterEach } from "vitest";
import {
  flushBatchGenerationPanelPromises,
  mockBatchPanelExportFlow,
  mockWindowOpen,
  mountBatchGenerationPanel,
  resetBatchGenerationPanelMocks,
  restoreBatchGenerationPanelMocks,
} from "./batch-generation-panel-test-utils";

describe("BatchGenerationPanel", () => {
  beforeEach(() => {
    resetBatchGenerationPanelMocks();
  });

  afterEach(() => {
    restoreBatchGenerationPanelMocks();
  });

  it("opens publish export API targets without stripping the api prefix", async () => {
    const openSpy = mockWindowOpen();
    mockBatchPanelExportFlow();

    const wrapper = await mountBatchGenerationPanel();
    await wrapper.find('[data-testid="batch-view-detail"]').trigger("click");
    await flushBatchGenerationPanelPromises();
    await wrapper.find('[data-testid="export-open"]').trigger("click");

    expect(openSpy).toHaveBeenCalledWith(
      "/api/novels/novel-1/publish-export?format=txt",
      "_blank",
    );
  });
});
