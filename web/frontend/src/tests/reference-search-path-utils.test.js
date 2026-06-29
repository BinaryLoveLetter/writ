import { describe, expect, it } from "vitest";
import {
  genreFilterPath,
  watchFolderPathFromResponse,
} from "../utils/referenceSearchAndStats";

describe("referenceSearchAndStats path utils", () => {
  it("builds encoded genre filter paths and extracts watch folder paths", () => {
    expect(genreFilterPath("都市 情感")).toBe(
      "/references/by-type/%E9%83%BD%E5%B8%82%20%E6%83%85%E6%84%9F",
    );
    expect(
      watchFolderPathFromResponse({
        data: { path: "D:/references" },
      }),
    ).toBe("D:/references");
    expect(watchFolderPathFromResponse(null)).toBe("");
  });
});
