import { describe, expect, it } from "vitest";
import { choicePayload } from "../utils/editorNarrativeTools";

describe("editor narrative branch choice payload utils", () => {
  it("builds choice payloads", () => {
    expect(choicePayload("choice-1")).toEqual({ choice_id: "choice-1" });
  });
});
