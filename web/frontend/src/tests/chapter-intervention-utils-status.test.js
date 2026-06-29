import { describe, expect, it } from "vitest";
import {
  executionStatusText,
  isRevisionBatchTerminal,
  priorityRank,
  priorityText,
  revisionBatchTerminalToast,
  selfCheckStatusText,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView status labels", () => {
  it("maps chapter priorities to stable labels and sort ranks", () => {
    expect(priorityRank("blocker")).toBe(0);
    expect(priorityRank("warning")).toBe(1);
    expect(priorityRank("ready")).toBe(2);
    expect(priorityRank("other")).toBe(3);

    expect(priorityText("blocker")).toBe("阻断");
    expect(priorityText("warning")).toBe("待优化");
    expect(priorityText("ready")).toBe("可复核");
    expect(priorityText("other")).toBe("未知");
  });

  it("maps self-check and execution status labels", () => {
    expect(selfCheckStatusText("missing")).toBe("缺失自检");
    expect(selfCheckStatusText("low_score")).toBe("自检低分");
    expect(selfCheckStatusText("unknown")).toBe("待复核");

    expect(executionStatusText("pending")).toBe("排队中");
    expect(executionStatusText("completed_with_issues")).toBe("已完成，有异常");
    expect(executionStatusText("unknown")).toBe("未知");
  });

  it("identifies terminal revision batches and user-facing terminal messages", () => {
    expect(isRevisionBatchTerminal("completed")).toBe(true);
    expect(isRevisionBatchTerminal("completed_with_issues")).toBe(true);
    expect(isRevisionBatchTerminal("running")).toBe(false);

    expect(revisionBatchTerminalToast("cancelled")).toBe("批量修订任务已取消");
    expect(revisionBatchTerminalToast("failed")).toBe("批量修订任务失败");
    expect(revisionBatchTerminalToast("completed_with_issues")).toBe(
      "批量修订已完成，但有异常项",
    );
    expect(revisionBatchTerminalToast("completed")).toBe(
      "批量修订低分章节已完成",
    );
  });
});
