import { describe, expect, it } from "vitest";
import {
  batchCharactersPayload,
  templateCharacterPayload,
} from "../utils/charactersPage";

describe("charactersPage payload utils", () => {
  it("builds template and batch payloads", () => {
    const templateChar = {
      name: "沈青",
      template_key: "protagonist",
    };
    const characters = [{ name: "沈青", role_type: "主角" }];

    expect(templateCharacterPayload(templateChar, "novel-1")).toEqual({
      novel_id: "novel-1",
      template_key: "protagonist",
      name: "沈青",
    });
    expect(batchCharactersPayload(characters, "novel-1")).toEqual({
      characters,
      novel_id: "novel-1",
    });
  });
});
