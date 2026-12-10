import { describe, expect, it } from "vitest";
import {
  addTrimmedUnique,
  removeAt,
  toggleListItem,
} from "../utils/novelDialogs";

describe("novelDialogs list utils", () => {
  it("updates genre lists immutably", () => {
    const source = ["玄幻", "悬疑"];

    expect(toggleListItem(source, "玄幻")).toEqual(["悬疑"]);
    expect(toggleListItem(source, "科幻")).toEqual(["玄幻", "悬疑", "科幻"]);
    expect(addTrimmedUnique(source, " 科幻 ")).toEqual([
      "玄幻",
      "悬疑",
      "科幻",
    ]);
    expect(addTrimmedUnique(source, "玄幻")).toBe(source);
    expect(addTrimmedUnique(source, "   ")).toBe(source);
    expect(removeAt(source, 1)).toEqual(["玄幻"]);
    expect(source).toEqual(["玄幻", "悬疑"]);
  });
});
