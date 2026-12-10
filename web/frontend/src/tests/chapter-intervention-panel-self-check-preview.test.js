import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  flushChapterInterventionPromises,
  mountChapterInterventionPanel,
  queueInterventions,
  queueSelfCheckQueue,
  resetChapterInterventionMocks,
} from "./chapter-intervention-panel-test-utils";

describe("ChapterInterventionPanel self-check queue preview", () => {
  beforeEach(() => {
    resetChapterInterventionMocks();
  });

  it("previews the queue before opening self-check plan action targets", async () => {
    queueInterventions();
    queueSelfCheckQueue("run_missing_self_checks", 1, "missing");

    const wrapper = await mountChapterInterventionPanel();

    await wrapper
      .get('[data-testid="self-check-action-run_missing_self_checks"]')
      .trigger("click");
    await flushChapterInterventionPromises();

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

  it("shows story scale health actions in queue preview", async () => {
    queueInterventions();
    queueSelfCheckQueue("run_story_scale_health_review", 1, "missing", {
      stageHealthActions: [
        {
          type: "run_story_scale_health_review",
          label: "执行终局/收束体检",
          story_scale_label: "短篇/短故事",
          next_check_chapter: 4,
          checklist: ["检查人物欲望、阻碍、代价是否已经形成闭环。"],
        },
      ],
    });

    const wrapper = await mountChapterInterventionPanel();

    await wrapper
      .get('[data-testid="self-check-action-run_missing_self_checks"]')
      .trigger("click");
    await flushChapterInterventionPromises();

    const action = wrapper.get(
      '[data-testid="self-check-stage-health-action"]',
    );
    expect(action.text()).toContain("执行终局/收束体检");
    expect(action.text()).toContain("短篇/短故事");
    expect(action.text()).toContain("第4章");
    expect(action.text()).toContain("检查人物欲望");
  });
});
