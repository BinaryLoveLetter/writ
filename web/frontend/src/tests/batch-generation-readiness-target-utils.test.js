import { describe, expect, it } from "vitest";
import { readinessActionTargets } from "../utils/batchGenerationView";

describe("batchGenerationView readiness target utils", () => {
  it("derives readiness action targets", () => {
    expect(
      readinessActionTargets({
        action: "export_all_passed",
        export_targets: ["/api/export/a"],
      }),
    ).toEqual({ apiTargets: ["/api/export/a"], novelTargets: [] });

    expect(
      readinessActionTargets({
        action: "export_all_passed",
        novel_ids: ["novel-1", "novel-2"],
      }),
    ).toEqual({
      apiTargets: [
        "/api/novels/novel-1/publish-export?format=txt",
        "/api/novels/novel-2/publish-export?format=txt",
      ],
      novelTargets: [],
    });

    expect(
      readinessActionTargets({
        action: "view_blockers",
        novel_ids: ["novel-1", "novel-2"],
      }),
    ).toEqual({ apiTargets: [], novelTargets: ["novel-1"] });
  });
});
