import { describe, expect, it } from "vitest";
import { referenceSmartSearchPayload } from "../utils/editorReferences";

describe("editor reference search utils", () => {
  it("builds smart search payloads", () => {
    expect(referenceSmartSearchPayload("科幻, 悬疑")).toEqual({
      query: "科幻, 悬疑",
      limit: 20,
    });
  });
});
