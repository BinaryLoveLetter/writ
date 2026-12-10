import { describe, expect, it } from "vitest";
import { batchCharactersFromInput } from "../utils/charactersPage";

describe("charactersPage batch utils", () => {
  it("parses batch character input into API rows", () => {
    expect(batchCharactersFromInput("  ", "novel-1")).toEqual([]);
    expect(
      batchCharactersFromInput("沈青,主角\n\n陆白\n  林晚 , 反派  ", "novel-1"),
    ).toEqual([
      { name: "沈青", role_type: "主角", novel_id: "novel-1" },
      { name: "陆白", role_type: "supporting", novel_id: "novel-1" },
      { name: "林晚", role_type: "反派", novel_id: "novel-1" },
    ]);
  });
});
