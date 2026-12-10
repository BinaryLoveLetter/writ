import { beforeEach, describe, expect, it } from "vitest";
import {
  loadGeneratorPreferences,
  saveGeneratorPreferences,
} from "../utils/generatorPreferences";

describe("generator preferences utils", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("saves and restores the last generator setup", () => {
    const saved = saveGeneratorPreferences({
      selectedScale: "custom",
      config: {
        total_chapters: 88,
        chapter_length: 3500,
        context_window: 8,
      },
      volumeList: [{ volume_number: 1, title: "自用卷" }],
    });

    expect(saved).toBe(true);
    expect(loadGeneratorPreferences()).toEqual(
      expect.objectContaining({
        selectedScale: "custom",
        config: expect.objectContaining({
          total_chapters: 88,
          chapter_length: 3500,
          context_window: 8,
          chapter_timeout_seconds: 600,
        }),
        volumeList: [{ volume_number: 1, title: "自用卷" }],
      }),
    );
  });

  it("ignores invalid stored preference payloads", () => {
    window.localStorage.setItem("writ.generator.preferences.v1", "{broken");

    expect(loadGeneratorPreferences()).toBeNull();
  });
});
