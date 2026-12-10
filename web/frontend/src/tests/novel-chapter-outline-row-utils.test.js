import { describe, expect, it } from "vitest";
import {
  newOutlineRow,
  nextOutlineNumber,
} from "../utils/novelChapterOutlines";

describe("novel chapter outline row utils", () => {
  it("builds default outline rows from chapters or existing outlines", () => {
    expect(
      nextOutlineNumber({
        outlines: [],
        chapters: [{ id: 1 }, { id: 2 }],
      }),
    ).toBe(3);
    expect(
      newOutlineRow({
        outlines: [{ chapter_number: 2 }, { chapter_number: 5 }],
        chapters: [],
      }),
    ).toEqual({
      chapter_number: 6,
      title: "",
      outline: "",
      isNew: true,
    });
  });
});
