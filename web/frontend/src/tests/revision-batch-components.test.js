import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import RevisionBatchBuilder from "../components/revision-batch/RevisionBatchBuilder.vue";
import RevisionDiffViewer from "../components/revision-batch/RevisionDiffViewer.vue";
import RevisionHistoryDrawer from "../components/revision-batch/RevisionHistoryDrawer.vue";
import {
  normalizeRevisionBatchItem,
  revisionBatchPayload,
  revisionDiffSummary,
  revisionHistoryStatusText,
} from "../utils/revisionBatchView";

const items = [
  {
    chapter_number: 1,
    title: "第一章",
    before_content: "旧稿",
    after_content: "新稿",
    expected_content_version: "v1",
    diff: {
      added_words: 2,
      removed_words: 1,
      changed_paragraphs: 1,
      diff_lines: ["@@ -1 +1 @@", "-旧稿", "+新稿"],
    },
    execution_status: "applied",
    revision_id: "rev-1",
  },
];

describe("revisionBatchView", () => {
  it("normalizes API fields and builds a confirmed payload", () => {
    const normalized = normalizeRevisionBatchItem(items[0]);
    expect(normalized).toMatchObject({
      chapterNumber: 1,
      beforeContent: "旧稿",
      expectedContentVersion: "v1",
      status: "applied",
    });

    const payload = revisionBatchPayload({
      items,
      selectedChapterNumbers: [1],
      startChapter: 1,
      endChapter: 1,
      previewOnly: true,
    });
    expect(payload.items[0]).toMatchObject({
      chapter_number: 1,
      before_content: "旧稿",
      after_content: "新稿",
      expected_content_version: "v1",
    });
    expect(payload.preview_only).toBe(true);
    expect(payload.confirm_apply).toBe(false);
  });

  it("summarizes diffs and history labels", () => {
    expect(
      revisionDiffSummary(normalizeRevisionBatchItem(items[0])),
    ).toMatchObject({
      addedWords: 2,
      removedWords: 1,
      changedParagraphs: 1,
    });
    expect(revisionHistoryStatusText("rolled_back")).toBe("已撤销");
  });
});

describe("revision batch components", () => {
  it("emits preview and apply payloads from the builder", async () => {
    const wrapper = mount(RevisionBatchBuilder, {
      props: { items, startChapter: 1, endChapter: 1 },
    });

    await wrapper
      .get('[data-testid="revision-batch-preview"]')
      .trigger("click");
    await wrapper.get('[data-testid="revision-batch-apply"]').trigger("click");

    expect(wrapper.emitted("preview")[0][0]).toMatchObject({
      preview_only: true,
      confirm_apply: false,
      chapter_numbers: [1],
    });
    expect(wrapper.emitted("apply")[0][0]).toMatchObject({
      preview_only: false,
      confirm_apply: true,
      chapter_numbers: [1],
    });
  });

  it("renders diff details and history undo actions", async () => {
    const diffWrapper = mount(RevisionDiffViewer, { props: { items } });
    expect(diffWrapper.text()).toContain("+2 / -1 词");
    expect(diffWrapper.text()).toContain("查看 unified diff");

    const historyWrapper = mount(RevisionHistoryDrawer, {
      props: {
        open: true,
        batch: { batch_id: "batch-1", status: "completed" },
        items,
      },
    });
    expect(historyWrapper.text()).toContain("撤销本章");
    expect(historyWrapper.text()).toContain("撤销整批");

    await historyWrapper
      .get('[data-testid="revision-history-undo-1"]')
      .trigger("click");
    await historyWrapper
      .get('[data-testid="revision-history-undo-batch"]')
      .trigger("click");
    expect(historyWrapper.emitted("undo-item")).toHaveLength(1);
    expect(historyWrapper.emitted("undo-batch")).toHaveLength(1);
  });
});
