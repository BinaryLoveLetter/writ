import { describe, expect, it } from "vitest";
import {
  foreshadowStatusText,
  resolveForeshadowPayload,
} from "../utils/novelForeshadows";

describe("novel foreshadow status utils", () => {
  it("builds resolve payloads and status labels", () => {
    expect(resolveForeshadowPayload(12)).toEqual({
      status: "resolved",
      actual_payoff_chapter: 12,
    });
    expect(foreshadowStatusText("planted")).toBe("已埋设");
    expect(foreshadowStatusText("custom")).toBe("custom");
  });
});
