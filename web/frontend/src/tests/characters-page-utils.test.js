import { describe, expect, it } from "vitest";
import {
  characterFormFromCharacter,
  defaultCharacterForm,
} from "../utils/charactersPage";

describe("charactersPage utils", () => {
  it("builds isolated default and edit character forms", () => {
    const form = defaultCharacterForm();

    expect(form).toEqual({
      name: "",
      role: "supporting",
      gender: "",
      age: "",
      personality: "",
      appearance: "",
      background: "",
      relationships: "",
    });
    expect(defaultCharacterForm()).not.toBe(form);

    expect(
      characterFormFromCharacter({
        name: "沈青",
        role: "protagonist",
        gender: "女",
        age: "27",
      }),
    ).toMatchObject({
      name: "沈青",
      role: "protagonist",
      gender: "女",
      age: "27",
      personality: "",
    });
  });
});
