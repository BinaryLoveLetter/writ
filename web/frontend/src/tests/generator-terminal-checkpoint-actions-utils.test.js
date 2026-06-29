import { describe, expect, it } from "vitest";
import { buildTerminalActions } from "../utils/generatorActions";

describe("generator terminal checkpoint actions utils", () => {
  it("builds checkpoint inspection actions for failed and cancelled generations", () => {
    expect(buildTerminalActions("novel-1", "failed")).toEqual([
      expect.objectContaining({ action: "inspect_checkpoint" }),
    ]);
    expect(buildTerminalActions("novel-1", "cancelled")).toEqual([
      expect.objectContaining({ action: "inspect_checkpoint" }),
    ]);
  });
});
