import { describe, expect, it } from "vitest";
import { novelHealthLevel } from "../utils/novelDetailData";

describe("novelDetailData utils", () => {
  it("derives health levels from scores", () => {
    expect(novelHealthLevel(null)).toBe("");
    expect(novelHealthLevel({ overall_health: 88 })).toBe("good");
    expect(novelHealthLevel({ overall_health: 60 })).toBe("warning");
    expect(novelHealthLevel({ overall_health: 59 })).toBe("danger");
  });
});
