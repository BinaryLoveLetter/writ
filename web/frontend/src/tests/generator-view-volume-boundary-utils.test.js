import { describe, expect, it } from "vitest";
import { updateVolumeTitleAt } from "../utils/generatorView";

describe("generatorView volume boundary utils", () => {
  it("leaves volume titles unchanged when the index is missing", () => {
    const volumes = [{ title: "第1卷" }];

    updateVolumeTitleAt(volumes, 5, "不会写入");

    expect(volumes).toEqual([{ title: "第1卷" }]);
  });
});
