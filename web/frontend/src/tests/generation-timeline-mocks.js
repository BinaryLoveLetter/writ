import axios from "../utils/axios";

export { DEFAULT_TIMELINE_PHASES } from "./generation-timeline-payloads";

export function mockPhaseOverview(phases = [], overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      success: true,
      data: {
        task_id: "test-task-1",
        status: "running",
        current_chapter: 3,
        total_chapters: 10,
        completed_chapters: 2,
        failed_chapters: 0,
        retry_count: 0,
        quality_score: null,
        error_summary: null,
        phases,
        ...overrides,
      },
    },
  });
}
