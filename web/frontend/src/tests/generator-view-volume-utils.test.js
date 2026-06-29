import { describe, expect, it } from "vitest";
import { updateVolumeTitleAt } from "../utils/generatorView";

describe("generatorView volume utils", () => {
  it("updates volume titles when the index exists", () => {
    const volumes = [{ title: "第1卷" }];
    updateVolumeTitleAt(volumes, 0, "新的标题");

    expect(volumes).toEqual([{ title: "新的标题" }]);
  });
});
