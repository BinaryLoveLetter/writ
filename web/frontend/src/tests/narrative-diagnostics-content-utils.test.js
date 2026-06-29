import { describe, expect, it } from "vitest";
import {
  goNoGoTitle,
  hasDiagnosticContent,
} from "../utils/narrativeDiagnosticsView";

describe("narrative diagnostics content utils", () => {
  it("detects content flags and formats go/no-go titles", () => {
    expect(
      hasDiagnosticContent({
        diagnostics: {},
        readiness: {},
        trend: { content_included: true },
        promptPreview: {},
      }),
    ).toBe(true);
    expect(
      hasDiagnosticContent({
        diagnostics: {},
        readiness: {},
        trend: {},
        promptPreview: {},
      }),
    ).toBe(false);

    expect(goNoGoTitle(true)).toContain("shadow prompt");
    expect(goNoGoTitle(false)).toContain("shadow prompt");
  });
});
