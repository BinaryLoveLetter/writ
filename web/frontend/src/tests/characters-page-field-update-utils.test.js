import { describe, expect, it } from "vitest";
import {
  defaultCharacterForm,
  updateKnownCharacterField,
} from "../utils/charactersPage";

describe("charactersPage field update utils", () => {
  it("updates known fields immutably and ignores unknown fields", () => {
    const form = defaultCharacterForm();
    const updated = updateKnownCharacterField(form, "name", "沈青");

    expect(updated).toEqual({ ...form, name: "沈青" });
    expect(form.name).toBe("");
    expect(updateKnownCharacterField(form, "unknown", "value")).toBe(form);
  });
});
