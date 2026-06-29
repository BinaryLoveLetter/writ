import { describe, expect, it } from "vitest";
import {
  chapterInterventionResponseData,
  chapterInterventionResponseFromAxios,
} from "../utils/chapterInterventionView";

describe("chapterInterventionView action utils", () => {
  it("normalizes action responses", () => {
    const nestedPayload = { batch_id: "batch-1" };
    const flatPayload = { revision_id: "rev-1" };
    const fallbackPayload = { status: "missing" };

    expect(
      chapterInterventionResponseFromAxios({ data: { data: nestedPayload } }),
    ).toBe(nestedPayload);
    expect(chapterInterventionResponseFromAxios({ data: flatPayload })).toBe(
      flatPayload,
    );
    expect(chapterInterventionResponseData({ data: nestedPayload })).toBe(
      nestedPayload,
    );
    expect(chapterInterventionResponseData(flatPayload)).toBe(flatPayload);
    expect(chapterInterventionResponseData(null, fallbackPayload)).toBe(
      fallbackPayload,
    );
  });
});
