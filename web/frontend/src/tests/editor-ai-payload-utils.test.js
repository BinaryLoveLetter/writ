import { describe, expect, it } from "vitest";
import { directorExpandPayload } from "../utils/editorAiActions";

describe("editorAiActions payload utils", () => {
  it("builds director payloads", () => {
    expect(
      directorExpandPayload({
        input: "  让冲突更强  ",
        inputType: "plot",
        novelId: "novel-1",
        chapterNumber: 6,
      }),
    ).toEqual({
      user_input: "让冲突更强",
      input_type: "plot",
      novel_id: "novel-1",
      chapter_number: 6,
    });

    expect(
      directorExpandPayload({
        input: "补足动机",
        inputType: "",
        novelId: "",
        chapterNumber: 0,
      }),
    ).toEqual({
      user_input: "补足动机",
      input_type: null,
    });
  });
});
