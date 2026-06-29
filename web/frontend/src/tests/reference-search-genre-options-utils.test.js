import { describe, expect, it } from "vitest";
import {
  genreOptionsFromResponse,
  genreOptionsFromTaxonomy,
} from "../utils/referenceSearchAndStats";

describe("referenceSearchAndStats genre options utils", () => {
  it("flattens taxonomy options and keeps first occurrence order", () => {
    expect(
      genreOptionsFromTaxonomy({
        玄幻: { sub_types: ["修仙", "东方"] },
        科幻: { sub_types: ["赛博", "东方"] },
        悬疑: {},
      }),
    ).toEqual(["修仙", "东方", "玄幻", "赛博", "科幻", "悬疑"]);
    expect(
      genreOptionsFromResponse({
        data: { 玄幻: { sub_types: ["修仙"] } },
      }),
    ).toEqual(["修仙", "玄幻"]);
  });
});
