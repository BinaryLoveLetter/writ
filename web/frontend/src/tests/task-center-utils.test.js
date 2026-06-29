import { describe, expect, it } from "vitest";
import { filterByNovelId } from "../utils/taskCenter";

describe("taskCenter utils", () => {
  it("derives novel scoped collections", () => {
    const records = [
      { id: "global" },
      { id: "novel-1-record", novel_id: "novel-1" },
      { id: "novel-2-record", novel_id: "novel-2" },
    ];
    expect(filterByNovelId(records, "novel-1").map((item) => item.id)).toEqual([
      "global",
      "novel-1-record",
    ]);
  });
});
