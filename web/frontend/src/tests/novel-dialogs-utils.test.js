import { describe, expect, it } from "vitest";
import { defaultCreateForm, normalizedGenres } from "../utils/novelDialogs";

describe("novelDialogs utils", () => {
  it("builds default create forms and normalizes genres", () => {
    expect(defaultCreateForm()).toEqual({
      title: "",
      author: "",
      genres: [],
      ending_style: "",
    });

    expect(normalizedGenres("  玄幻, 悬疑 ,, 科幻 ")).toEqual([
      "玄幻",
      "悬疑",
      "科幻",
    ]);
    expect(normalizedGenres(["都市", "历史"])).toEqual(["都市", "历史"]);
    expect(normalizedGenres(null)).toEqual([]);
  });
});
