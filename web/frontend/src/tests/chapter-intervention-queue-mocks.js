import axios from "../utils/axios";

export function mockQueue(
  actionType = "run_missing_self_checks",
  chapterNumber = 1,
  status = "missing",
  options = {},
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
          stage_health_action_count: options.stageHealthActions?.length || 0,
        },
        items,
        stage_health_actions: options.stageHealthActions || [],
        safeguards: {
          no_llm_calls: true,
          no_content_returned: true,
          requires_explicit_execution: true,
        },
      },
    },
  });
}
