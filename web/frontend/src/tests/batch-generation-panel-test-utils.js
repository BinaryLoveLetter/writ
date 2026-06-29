import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import BatchGenerationPanel from "../components/BatchGenerationPanel.vue";
import { makeBatch, makeBatchItem } from "./batch-generation-mocks";
import {
  batchPanelCostReportPayload,
  batchPanelExportSummaryPayload,
} from "./batch-generation-payloads";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  delete: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetBatchGenerationPanelMocks() {
  vi.clearAllMocks();
}

export function restoreBatchGenerationPanelMocks() {
  vi.restoreAllMocks();
}

export function mockWindowOpen() {
  return vi.spyOn(window, "open").mockImplementation(() => null);
}

export function completedBatchForPanelExport() {
  return makeBatch({
    status: "completed",
    total_items: 1,
    completed_items: 1,
    failed_items: 0,
    items: [
      makeBatchItem({
        status: "completed",
        config: { total_chapters: 3 },
        completed_chapters: [1, 2, 3],
        completed_chapter_count: 3,
        publish_readiness_score: 96,
        export_status: "ready",
      }),
    ],
    events: [],
  });
}

export function mockBatchPanelExportFlow(
  completedBatch = completedBatchForPanelExport(),
) {
  axios.get.mockImplementation((url) => {
    if (url === "/novels/") {
      return Promise.resolve({
        data: { data: [{ id: "novel-1", title: "可导出小说" }] },
      });
    }
    if (url === "/generator/batches") {
      return Promise.resolve({ data: { data: [completedBatch] } });
    }
    if (url === "/generator/batches/batch-1") {
      return Promise.resolve({ data: { data: completedBatch } });
    }
    if (url === "/generator/batches/batch-1/readiness-summary") {
      return Promise.resolve({
        data: { data: { publishable: 1, next_actions: [] } },
      });
    }
    if (url === "/generator/batches/batch-1/export-summary") {
      return Promise.resolve({
        data: { data: batchPanelExportSummaryPayload() },
      });
    }
    if (url === "/generator/batches/batch-1/cost-report") {
      return Promise.resolve({
        data: { data: batchPanelCostReportPayload() },
      });
    }
    if (url === "/generator/batches/batch-1/diagnostics") {
      return Promise.resolve({
        data: { data: { summary: {}, items: [] } },
      });
    }
    return Promise.resolve({ data: { data: [] } });
  });
}

export function flushBatchGenerationPanelPromises() {
  return flushPromises();
}

export async function mountBatchGenerationPanel() {
  const wrapper = mount(BatchGenerationPanel);
  await flushBatchGenerationPanelPromises();
  return wrapper;
}
