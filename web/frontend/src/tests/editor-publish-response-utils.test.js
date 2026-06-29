import { describe, expect, it } from "vitest";
import { publishResultFromResponse } from "../utils/editorResponseData";

describe("editor publish response utils", () => {
  it("normalizes publish action responses with an object fallback", () => {
    const result = { file_path: "exports/book.epub" };

    expect(publishResultFromResponse({ data: result })).toBe(result);
    expect(publishResultFromResponse({})).toEqual({});
    expect(publishResultFromResponse(null, { status: "queued" })).toEqual({
      status: "queued",
    });
  });
});
