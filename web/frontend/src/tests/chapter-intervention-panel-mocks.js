import axios from "../utils/axios";

export * from "./chapter-intervention-low-score-mocks";
export * from "./chapter-intervention-revision-batch-mocks";

export function mockInterventions() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        summary: {
          total: 2,
          blocker: 1,
          warning: 1,
          ready: 0,
          llm_calls: false,
        },
        chapters: [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "第一章",
            word_count: 800,
            target_words: 1200,
            has_self_check: false,
            issue_count: 1,
            priority: "blocker",
            issues: [
              {
                code: "chapter.low_word_count",
                suggestion: "扩写本章",
              },
            ],
          },
          {
            chapter_id: "chapter-2",
            chapter_number: 2,
            title: "第二章",
            word_count: 1100,
            target_words: 1200,
            has_self_check: true,
            self_check_rating: "good",
            issue_count: 0,
            priority: "warning",
            issues: [],
          },
        ],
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
          checked_count: 1,
          coverage_pct: 50,
          missing_count: 1,
          invalid_count: 0,
          low_score_count: 0,
          ok_count: 1,
          min_required_score: 75,
          needs_action: true,
        },
        actions: [
          {
            type: "run_missing_self_checks",
            label: "补齐缺失自检",
            count: 1,
            requires_llm: true,
          },
        ],
        chapters: [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "第一章",
            status: "missing",
            action: { label: "运行章节自检" },
          },
          {
            chapter_id: "chapter-2",
            chapter_number: 2,
            title: "第二章",
            status: "ok",
            action: { label: "查看自检结果" },
          },
        ],
      },
    },
  });
}

export function mockEmptyInterventionsWithMissingSelfCheckPlan() {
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
          total_chapters: 1,
          checked_count: 0,
          coverage_pct: 0,
          missing_count: 1,
          invalid_count: 0,
          low_score_count: 0,
          ok_count: 0,
          min_required_score: 75,
          needs_action: true,
        },
        actions: [
          {
            type: "run_missing_self_checks",
            label: "补齐缺失自检",
            count: 1,
            requires_llm: true,
          },
        ],
        chapters: [
          {
            chapter_id: "chapter-1",
            chapter_number: 1,
            title: "第一章",
            status: "missing",
            action: { label: "运行章节自检" },
          },
        ],
      },
    },
  });
}

export function mockExecution(chapterNumber = 1) {
  axios.post.mockResolvedValueOnce({
    data: {
      data: {
        action_type: "run_missing_self_checks",
        llm_calls: true,
        content_included: false,
        dry_run: false,
        summary: {
          total_items: 1,
          executable_items: 1,
          completed_count: 1,
          failed_count: 0,
          skipped_count: 0,
          llm_calls_performed: 1,
          max_llm_calls: 1,
          content_returned: false,
        },
        results: [
          {
            chapter_id: `chapter-${chapterNumber}`,
            chapter_number: chapterNumber,
            title: `Chapter ${chapterNumber}`,
            status_before: "missing",
            execution_status: "completed",
            saved: true,
            overall_rating: "PASS",
            overall_score: 92,
            llm_call_performed: true,
            content_included: false,
            check_result_included: false,
          },
        ],
        safeguards: {
          content_returned: false,
          check_result_returned: false,
        },
      },
    },
  });
}
