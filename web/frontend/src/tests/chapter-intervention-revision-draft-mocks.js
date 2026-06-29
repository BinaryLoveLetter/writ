import axios from "../utils/axios";

export function mockRevisionDraft(chapterNumber = 2) {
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

export function mockRevisionApply(chapterNumber = 2) {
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

export function mockRevisionRollback(chapterNumber = 2) {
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
