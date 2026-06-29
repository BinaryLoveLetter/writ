import { describe, expect, it } from "vitest";
import { templateOptionsFromPresets } from "../utils/charactersPage";

describe("charactersPage template response utils", () => {
  it("maps preset templates with label and role fallbacks", () => {
    expect(templateOptionsFromPresets(null)).toEqual([]);
    expect(
      templateOptionsFromPresets({
        protagonist: { label: "主角", role: "protagonist" },
        mentor: {},
      }),
    ).toEqual([
      { key: "protagonist", label: "主角", role: "protagonist" },
      { key: "mentor", label: "mentor", role: "supporting" },
    ]);
  });
});
