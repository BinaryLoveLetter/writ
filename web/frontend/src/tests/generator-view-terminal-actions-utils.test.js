import { describe, expect, it } from "vitest";
import { buildTerminalActions } from "../utils/generatorView";

describe("generatorView terminal actions re-export", () => {
  it("re-exports generator terminal action helpers", () => {
    expect(buildTerminalActions("novel-1", "failed")).toEqual([
      expect.objectContaining({ action: "inspect_checkpoint" }),
    ]);
  });
});
