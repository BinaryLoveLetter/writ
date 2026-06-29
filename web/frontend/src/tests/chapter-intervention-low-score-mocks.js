import axios from "../utils/axios";
import { createPartiallyCompletedRevisionBatchPayload } from "./chapter-intervention-revision-batch-mocks";

export * from "./chapter-intervention-queue-mocks";
export * from "./chapter-intervention-revision-draft-mocks";

export function mockLowScoreInterventions() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        summary: { total: 0, blocker: 0, warning: 0, ready: 0 },
        chapters: [],
      },
    },
  });
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        llm_calls: false,
        content_included: false,
        summary: {
          total_chapters: 2,
          checked_count: 2,
          coverage_pct: 100,
          missing_count: 0,
          invalid_count: 0,
          low_score_count: 2,
          ok_count: 0,
          min_required_score: 75,
          needs_action: true,
        },
        actions: [
          {
            type: "revise_low_score_chapters",
            label: "修订低分章节",
            count: 2,
            requires_llm: false,
          },
        ],
        chapters: [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "Chapter 1",
            status: "low_score",
            action: { label: "修订后重跑自检" },
          },
          {
            chapter_id: "chapter-2",
            chapter_number: 2,
            title: "Chapter 2",
            status: "low_score",
            action: { label: "修订后重跑自检" },
          },
        ],
      },
    },
  });
}

export function mockLowScoreInterventionsWithLatestBatch() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        summary: { total: 0, blocker: 0, warning: 0, ready: 0 },
        chapters: [],
      },
    },
  });
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        llm_calls: false,
        content_included: false,
        summary: {
          total_chapters: 2,
          checked_count: 2,
          coverage_pct: 100,
          missing_count: 0,
          invalid_count: 0,
          low_score_count: 2,
          ok_count: 0,
          min_required_score: 75,
          needs_action: true,
        },
        latest_revision_batch: createPartiallyCompletedRevisionBatchPayload({
          status: "running",
          recoverable: true,
        }),
        actions: [
          {
            type: "revise_low_score_chapters",
            label: "\u4fee\u8ba2\u4f4e\u5206\u7ae0\u8282",
            count: 2,
            requires_llm: false,
          },
        ],
        chapters: [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "Chapter 1",
            status: "low_score",
            action: { label: "\u4fee\u8ba2\u540e\u91cd\u8dd1\u81ea\u68c0" },
          },
          {
            chapter_id: "chapter-2",
            chapter_number: 2,
            title: "Chapter 2",
            status: "low_score",
            action: { label: "\u4fee\u8ba2\u540e\u91cd\u8dd1\u81ea\u68c0" },
          },
        ],
      },
    },
  });
}

export function mockLowScoreSelfCheckPlan({ includeOkChapter = false } = {}) {
  const chapters = [
    ...(includeOkChapter
      ? [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "第一章",
            status: "ok",
            action: { label: "查看自检结果" },
          },
        ]
      : []),
    {
      chapter_id: "chapter-2",
      chapter_number: 2,
      title: "第二章",
      status: "low_score",
      action: { label: "修订后重跑自检" },
    },
  ];

  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        summary: { total: 0, blocker: 0, warning: 0, ready: 0 },
        chapters: [],
      },
    },
  });
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        llm_calls: false,
        content_included: false,
        summary: {
          total_chapters: chapters.length,
          checked_count: chapters.length,
          coverage_pct: 100,
          missing_count: 0,
          invalid_count: 0,
          low_score_count: 1,
          ok_count: includeOkChapter ? 1 : 0,
          min_required_score: 75,
          needs_action: true,
        },
        actions: [
          {
            type: "revise_low_score_chapters",
            label: "修订低分章节",
            count: 1,
            requires_llm: false,
          },
        ],
        chapters,
      },
    },
  });
}
