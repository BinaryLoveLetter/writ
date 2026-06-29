import { describe, expect, it } from "vitest";
import { severityLabel, typeLabel } from "../utils/characterIssuesView";

describe("characterIssuesView label helpers", () => {
  it("maps issue labels and severity copy", () => {
    expect(typeLabel("dead_character_active")).toBe("死亡角色行动");
    expect(typeLabel("unknown_type")).toBe("unknown_type");
    expect(severityLabel("critical")).toBe("🔴 严重");
    expect(severityLabel("warning")).toBe("🟡 提醒");
  });
});
