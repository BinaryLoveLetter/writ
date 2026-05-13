import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import ChapterInterventionPanel from "../components/ChapterInterventionPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

import axios from "../utils/axios";

describe("ChapterInterventionPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.useRealTimers();
  });

  function mockInterventions() {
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

  function mockLowScoreInterventions() {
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
              label: "淇浣庡垎绔犺妭",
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
              action: { label: "淇鍚庨噸璺戣嚜妫€" },
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status: "low_score",
              action: { label: "淇鍚庨噸璺戣嚜妫€" },
            },
          ],
        },
      },
    });
  }

  function mockLowScoreInterventionsWithLatestBatch() {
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
          latest_revision_batch: {
            batch_id: "batch-1",
            novel_id: "novel-1",
            status: "running",
            recoverable: true,
            llm_calls: true,
            content_included: false,
            draft_content_included: false,
            check_result_included: false,
            summary: {
              total_items: 2,
              completed_count: 1,
              failed_count: 0,
              skipped_count: 0,
              pending_count: 1,
              estimated_llm_calls: 4,
              llm_calls_performed: 2,
              max_llm_calls: 4,
              auto_apply: true,
              rerun_self_check: true,
              rollback_available_count: 1,
              passed_count: 1,
            },
            results: [
              {
                chapter_id: "chapter-1",
                chapter_number: 1,
                title: "Chapter 1",
                status_before: "low_score",
                execution_status: "completed",
                revision_id: "rev-batch-1",
                rollback_available: true,
                passed_after_apply: true,
                overall_score_before: 60,
                overall_score_after: 92,
                overall_rating_after: "PASS",
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
              {
                chapter_id: "chapter-2",
                chapter_number: 2,
                title: "Chapter 2",
                status_before: "low_score",
                execution_status: "pending",
                revision_id: "",
                rollback_available: false,
                overall_score_before: 62,
                overall_score_after: null,
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              },
            ],
          },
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

  it("loads and renders chapter intervention summaries", async () => {
    mockInterventions();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith("/chapters/interventions/novel-1");
    expect(axios.get).toHaveBeenCalledWith("/chapters/self-check-plan/novel-1");
    expect(wrapper.text()).toContain("章节人工干预");
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "50% 覆盖",
    );
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "补齐缺失自检 1",
    );
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "需 LLM",
    );
    expect(wrapper.text()).toContain("#1 第一章");
    expect(wrapper.text()).toContain("chapter.low_word_count");
    expect(wrapper.text()).toContain("扩写本章");
    expect(wrapper.text()).toContain("自检 good");
  });

  it("renders the self-check plan when intervention chapters are empty", async () => {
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

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    expect(wrapper.find(".intervention-empty").exists()).toBe(false);
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain(
      "补齐缺失自检 1",
    );
    expect(wrapper.find(".intervention-list").exists()).toBe(false);
  });

  function mockQueue(
    actionType = "run_missing_self_checks",
    chapterNumber = 1,
    status = "missing",
  ) {
    const items =
      status === "low_score" && chapterNumber === 0
        ? [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "第一章",
              status,
              next_step_label: "修订后重跑自检",
              llm_required_for_next_step: false,
              requires_revision: true,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status,
              next_step_label: "修订后重跑自检",
              llm_required_for_next_step: false,
              requires_revision: true,
            },
          ]
        : [
            {
              chapter_id: `chapter-${chapterNumber}`,
              chapter_number: chapterNumber,
              title: chapterNumber === 1 ? "第一章" : "第二章",
              status,
              next_step_label:
                status === "low_score" ? "修订后重跑自检" : "运行章节自检",
              llm_required_for_next_step: status !== "low_score",
              requires_revision: status === "low_score",
            },
          ];
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          action_type: actionType,
          llm_calls: false,
          content_included: false,
          dry_run: true,
          summary: {
            total_items: items.length,
            estimated_llm_calls: status === "low_score" ? 0 : 1,
            estimated_revision_llm_calls:
              status === "low_score" ? items.length * 2 : 0,
            estimated_total_llm_calls:
              status === "low_score" ? items.length * 2 : 1,
            revision_count: status === "low_score" ? items.length : 0,
            requires_user_confirmation: true,
            first_chapter_number: items[0]?.chapter_number || chapterNumber,
            first_status: status,
          },
          items,
          safeguards: {
            no_llm_calls: true,
            no_content_returned: true,
            requires_explicit_execution: true,
          },
        },
      },
    });
  }

  function mockExecution(chapterNumber = 1) {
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

  function mockRevisionDraft(chapterNumber = 2) {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          novel_id: "novel-1",
          chapter_id: `chapter-${chapterNumber}`,
          chapter_number: chapterNumber,
          title: `Chapter ${chapterNumber}`,
          status_before: "low_score",
          overall_score_before: 60,
          overall_rating_before: "bad",
          llm_calls: true,
          saved: false,
          draft_only: true,
          original_content_included: false,
          check_result_included: false,
          draft_content_included: true,
          original_word_count: 1200,
          draft_word_count: 18,
          draft_content: "这是只供人工确认的修订草稿。",
          safeguards: {
            does_not_overwrite_chapter: true,
            requires_manual_apply: true,
            rerun_self_check_after_apply: true,
          },
        },
      },
    });
  }

  function mockRevisionApply(chapterNumber = 2) {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          revision_id: "rev-1",
          novel_id: "novel-1",
          chapter_id: `chapter-${chapterNumber}`,
          chapter_number: chapterNumber,
          title: `Chapter ${chapterNumber}`,
          status_before: "low_score",
          status_after_apply: "ok",
          saved: true,
          draft_applied: true,
          snapshot_created: true,
          rollback_available: true,
          rerun_self_check: true,
          self_check_status: "completed",
          self_check: {
            overall_rating: "PASS",
            overall_score: 92,
            saved: true,
          },
          passed_after_apply: true,
          min_required_score: 75,
          llm_calls: true,
          content_included: false,
          original_content_included: false,
          draft_content_included: false,
          check_result_included: false,
          word_count_before: 1200,
          word_count_after: 1320,
          applied_at: "2026-05-11T00:00:00Z",
        },
      },
    });
  }

  function mockRevisionRollback(chapterNumber = 2) {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          revision_id: "rev-1",
          novel_id: "novel-1",
          chapter_id: `chapter-${chapterNumber}`,
          chapter_number: chapterNumber,
          title: `Chapter ${chapterNumber}`,
          rolled_back: true,
          status: "rolled_back",
          self_check_restored: true,
          llm_calls: false,
          content_included: false,
          check_result_included: false,
          restored_word_count: 1200,
          rolled_back_at: "2026-05-11T00:05:00Z",
        },
      },
    });
  }

  function mockRevisionBatch() {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "completed",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 2,
            failed_count: 0,
            skipped_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 4,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 2,
            passed_count: 2,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "第一章",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 60,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-2",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 62,
              overall_score_after: 90,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchStart() {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "pending",
          llm_calls: false,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 0,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 2,
            estimated_llm_calls: 4,
            llm_calls_performed: 0,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 0,
            passed_count: 0,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 60,
              overall_score_after: null,
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 62,
              overall_score_after: null,
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchStatus() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "completed",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 2,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 4,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 2,
            passed_count: 2,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 60,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-2",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 62,
              overall_score_after: 90,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchCancel() {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "cancelled",
          llm_calls: false,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 0,
            failed_count: 0,
            skipped_count: 2,
            pending_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 0,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 0,
            passed_count: 0,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "skipped",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 60,
              overall_score_after: null,
              error: "cancelled_by_user",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "skipped",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 62,
              overall_score_after: null,
              error: "cancelled_by_user",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchStatusWithFailure() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "completed_with_issues",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 1,
            failed_count: 1,
            skipped_count: 0,
            pending_count: 0,
            estimated_llm_calls: 4,
            llm_calls_performed: 2,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 1,
            passed_count: 1,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 60,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "failed",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 62,
              overall_score_after: null,
              error: "RuntimeError: details redacted",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchResume() {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "pending",
          recoverable: false,
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 1,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 1,
            estimated_llm_calls: 4,
            llm_calls_performed: 2,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 1,
            passed_count: 1,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-1",
              rollback_available: true,
              passed_after_apply: true,
              overall_score_before: 60,
              overall_score_after: 92,
              overall_rating_after: "PASS",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 62,
              overall_score_after: null,
              error: "",
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  function mockRevisionBatchRetryStart() {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          batch_id: "batch-1",
          novel_id: "novel-1",
          status: "pending",
          llm_calls: true,
          content_included: false,
          draft_content_included: false,
          check_result_included: false,
          summary: {
            total_items: 2,
            completed_count: 1,
            failed_count: 0,
            skipped_count: 0,
            pending_count: 1,
            estimated_llm_calls: 4,
            llm_calls_performed: 2,
            max_llm_calls: 4,
            auto_apply: true,
            rerun_self_check: true,
            rollback_available_count: 1,
            passed_count: 1,
          },
          results: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "Chapter 1",
              status_before: "low_score",
              execution_status: "completed",
              revision_id: "rev-batch-1",
              rollback_available: true,
              overall_score_before: 60,
              overall_score_after: 92,
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "Chapter 2",
              status_before: "low_score",
              execution_status: "pending",
              revision_id: "",
              rollback_available: false,
              overall_score_before: 62,
              overall_score_after: null,
              content_included: false,
              draft_content_included: false,
              check_result_included: false,
            },
          ],
        },
      },
    });
  }

  it("previews the queue before opening self-check plan action targets", async () => {
    mockInterventions();
    mockQueue("run_missing_self_checks", 1, "missing");

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper
      .get('[data-testid="self-check-action-run_missing_self_checks"]')
      .trigger("click");
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1",
      {
        params: { action_type: "run_missing_self_checks", limit: 8 },
      },
    );
    expect(wrapper.get('[data-testid="self-check-queue"]').text()).toContain(
      "预计 1 次 LLM",
    );
    await wrapper
      .get('[data-testid="self-check-queue-open-first"]')
      .trigger("click");
    expect(wrapper.emitted("open-chapter")).toEqual([[1]]);
  });

  it("executes a confirmed missing self-check queue and renders metadata-only results", async () => {
    mockInterventions();
    mockQueue("run_missing_self_checks", 1, "missing");
    mockExecution(1);
    mockInterventions();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    await wrapper
      .get('[data-testid="self-check-action-run_missing_self_checks"]')
      .trigger("click");
    await flushPromises();

    await wrapper
      .get('[data-testid="self-check-queue-execute"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/execute",
      {
        action_type: "run_missing_self_checks",
        limit: 1,
        confirm_llm: true,
        max_llm_calls: 1,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).toContain("1 完成");
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).toContain("PASS");
    expect(
      wrapper.get('[data-testid="self-check-queue-result"]').text(),
    ).not.toContain("RAW_SELF_CHECK_TEXT");
  });

  it("previews the first low-score chapter from the low-score action", async () => {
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
            low_score_count: 1,
            ok_count: 1,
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
          chapters: [
            {
              chapter_id: "chapter-1",
              chapter_number: 1,
              title: "第一章",
              status: "ok",
              action: { label: "查看自检结果" },
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status: "low_score",
              action: { label: "修订后重跑自检" },
            },
          ],
        },
      },
    });

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 2, "low_score");
    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();

    expect(wrapper.get('[data-testid="self-check-queue"]').text()).toContain(
      "预计 2 次 LLM",
    );
    await wrapper.get('[data-testid="self-check-queue-item"]').trigger("click");
    expect(wrapper.emitted("open-chapter")).toEqual([[2]]);
  });

  it("creates a draft-only revision for a low-score queue item", async () => {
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
            checked_count: 1,
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 1,
            ok_count: 0,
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
          chapters: [
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status: "low_score",
              action: { label: "修订后重跑自检" },
            },
          ],
        },
      },
    });

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 2, "low_score");
    mockRevisionDraft(2);
    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();

    await wrapper
      .get('[data-testid="self-check-revision-draft"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-draft",
      {
        chapter_number: 2,
        confirm_llm: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("修订草稿");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("未保存");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).toContain("这是只供人工确认的修订草稿");
    expect(
      wrapper.get('[data-testid="self-check-revision-draft-result"]').text(),
    ).not.toContain("低分章节原文");
  });

  it("applies a revision draft, reruns self-check, and rolls back by revision id", async () => {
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
            checked_count: 1,
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 1,
            ok_count: 0,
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
          chapters: [
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status: "low_score",
              action: { label: "修订后重跑自检" },
            },
          ],
        },
      },
    });

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 2, "low_score");
    mockRevisionDraft(2);
    mockRevisionApply(2);
    mockInterventions();
    mockRevisionRollback(2);
    mockInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();
    await wrapper
      .get('[data-testid="self-check-revision-draft"]')
      .trigger("click");
    await flushPromises();
    await wrapper
      .get('[data-testid="self-check-revision-apply"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-apply",
      {
        chapter_number: 2,
        draft_content: "这是只供人工确认的修订草稿。",
        confirm_apply: true,
        rerun_self_check: true,
        confirm_llm: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("修订结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("复检通过");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).toContain("PASS");
    expect(
      wrapper.get('[data-testid="self-check-revision-apply-result"]').text(),
    ).not.toContain("低分章节原文");

    await wrapper
      .get('[data-testid="self-check-revision-rollback"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revisions/rev-1/rollback",
      {
        confirm_rollback: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-rollback-result"]').text(),
    ).toContain("回滚结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-rollback-result"]').text(),
    ).toContain("已回滚");
  });

  it("starts a low-score revision batch, polls status, and rolls back one batch item", async () => {
    vi.useFakeTimers();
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
              title: "第一章",
              status: "low_score",
              action: { label: "修订后重跑自检" },
            },
            {
              chapter_id: "chapter-2",
              chapter_number: 2,
              title: "第二章",
              status: "low_score",
              action: { label: "修订后重跑自检" },
            },
          ],
        },
      },
    });

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 0, "low_score");
    mockRevisionBatchStart();
    mockRevisionBatchStatus();
    mockInterventions();
    mockRevisionRollback(1);
    mockInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/self-check-queue/novel-1/revision-batch/start",
      {
        limit: 2,
        confirm_llm: true,
        max_llm_calls: 4,
        auto_apply: true,
        rerun_self_check: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("\u6392\u961f\u4e2d");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5f85\u6267\u884c");

    await vi.advanceTimersByTimeAsync(1200);
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1",
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("批量修订结果");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 完成");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("60 → 92");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).not.toContain("低分章节原文");

    await wrapper
      .get('[data-testid="self-check-revision-batch-rollback-1"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revisions/rev-batch-1/rollback",
      {
        confirm_rollback: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("已回滚");
  });

  it("can cancel a pending low-score revision batch", async () => {
    vi.useFakeTimers();
    mockLowScoreInterventions();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 0, "low_score");
    mockRevisionBatchStart();
    mockRevisionBatchCancel();
    mockInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-cancel"]').exists(),
    ).toBe(true);
    await wrapper
      .get('[data-testid="self-check-revision-batch-cancel"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/cancel",
      {
        confirm_cancel: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("\u5df2\u53d6\u6d88");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5df2\u8df3\u8fc7");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-cancel"]').exists(),
    ).toBe(false);
  });

  it("can retry failed low-score revision batch items", async () => {
    vi.useFakeTimers();
    mockLowScoreInterventions();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockQueue("revise_low_score_chapters", 0, "low_score");
    mockRevisionBatchStart();
    mockRevisionBatchStatusWithFailure();
    mockInterventions();
    mockRevisionBatchRetryStart();
    mockRevisionBatchStatus();
    mockInterventions();

    await wrapper
      .get('[data-testid="self-check-action-revise_low_score_chapters"]')
      .trigger("click");
    await flushPromises();
    await wrapper
      .get('[data-testid="self-check-revision-batch"]')
      .trigger("click");
    await flushPromises();
    await vi.advanceTimersByTimeAsync(1200);
    await flushPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 \u5931\u8d25");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-retry"]').exists(),
    ).toBe(true);

    await wrapper
      .get('[data-testid="self-check-revision-batch-retry"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/retry-failed",
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 \u5f85\u6267\u884c");

    await vi.advanceTimersByTimeAsync(1200);
    await flushPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 \u5b8c\u6210");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-retry"]').exists(),
    ).toBe(false);
  });

  it("can restore a stale interrupted low-score revision batch after reload", async () => {
    vi.useFakeTimers();
    mockLowScoreInterventionsWithLatestBatch();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    mockRevisionBatchResume();
    mockRevisionBatchStatus();
    mockInterventions();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 待执行");
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-resume"]').exists(),
    ).toBe(true);

    await wrapper
      .get('[data-testid="self-check-revision-batch-resume"]')
      .trigger("click");
    await flushPromises();

    expect(axios.post).toHaveBeenCalledWith(
      "/chapters/revision-batches/batch-1/resume",
      {
        confirm_resume: true,
      },
    );
    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("1 待执行");

    await vi.advanceTimersByTimeAsync(1200);
    await flushPromises();

    expect(
      wrapper.get('[data-testid="self-check-revision-batch-result"]').text(),
    ).toContain("2 完成");
    expect(
      wrapper.find('[data-testid="self-check-revision-batch-resume"]').exists(),
    ).toBe(false);
  });

  it("emits chapter actions", async () => {
    mockInterventions();

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: "novel-1" },
    });
    await flushPromises();

    const buttons = wrapper.findAll("button");
    await buttons.find((button) => button.text() === "编辑").trigger("click");
    await buttons.find((button) => button.text() === "清单").trigger("click");
    await buttons.find((button) => button.text() === "审计").trigger("click");

    expect(wrapper.emitted("open-chapter")).toEqual([[1]]);
    expect(wrapper.emitted("run-checklist")).toEqual([[1]]);
    expect(wrapper.emitted("run-quality-check")).toEqual([[1]]);
  });
});
