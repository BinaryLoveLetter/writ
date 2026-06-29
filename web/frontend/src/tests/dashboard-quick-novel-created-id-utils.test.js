import { describe, expect, it } from "vitest";
import { resolveCreatedNovelId } from "../utils/dashboardView";

describe("dashboardView quick novel created id utils", () => {
  it("resolves created novel ids from supported response shapes", () => {
    expect(resolveCreatedNovelId({ data: { novel_id: "a" } })).toBe("a");
    expect(resolveCreatedNovelId({ data: { id: "b" } })).toBe("b");
    expect(resolveCreatedNovelId({ novel_id: "c" })).toBe("c");
    expect(resolveCreatedNovelId({ id: "d" })).toBe("d");
    expect(resolveCreatedNovelId({ data: {} })).toBe(null);
  });
});
