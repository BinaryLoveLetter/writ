import { describe, expect, it } from "vitest";
import { buildTerminalActions } from "../utils/generatorActions";

describe("generator terminal actions utils", () => {
  it("builds terminal follow-up actions by generation status", () => {
    expect(buildTerminalActions("", "completed")).toEqual([]);
    expect(buildTerminalActions("novel-1", "completed")).toEqual([
      expect.objectContaining({ action: "self_check_queue" }),
      expect.objectContaining({ action: "publish_readiness" }),
      expect.objectContaining({
        action: "export",
        target: "/api/novels/novel-1/publish-export?format=txt",
      }),
    ]);
    expect(buildTerminalActions("novel-1", "completed", 2)).toEqual([
      expect.objectContaining({
        action: "review_failed_chapters",
        target: "/api/novels/health/novel-1",
      }),
      expect.objectContaining({ action: "resume_or_regenerate" }),
    ]);
  });
});
