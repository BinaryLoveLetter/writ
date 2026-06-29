import { describe, expect, it } from "vitest";
import { vectorDiagnosticsFromResponse } from "../utils/vectorDiagnosticsView";

describe("vectorDiagnosticsView response utils", () => {
  it("normalizes diagnostics response envelopes", () => {
    const diagnostics = {
      readiness: "ready",
      dependencies: [{ name: "faiss", available: true }],
    };
    const fallback = { readiness: "unavailable" };

    expect(
      vectorDiagnosticsFromResponse({ success: true, data: diagnostics }),
    ).toBe(diagnostics);
    expect(vectorDiagnosticsFromResponse(diagnostics)).toBe(diagnostics);
    expect(
      vectorDiagnosticsFromResponse({ success: false, data: diagnostics }),
    ).toBeNull();
    expect(
      vectorDiagnosticsFromResponse(
        { success: false, data: diagnostics },
        fallback,
      ),
    ).toBe(fallback);
    expect(vectorDiagnosticsFromResponse(null, fallback)).toBe(fallback);
  });
});
