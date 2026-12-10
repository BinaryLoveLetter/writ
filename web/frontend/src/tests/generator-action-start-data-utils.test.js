import { describe, expect, it } from "vitest";
import { generatorStartData } from "../utils/generatorActions";

describe("generatorActions start data utils", () => {
  it("unwraps generator start response payloads", () => {
    expect(
      generatorStartData({ data: { data: { task_id: "task-1" } } }),
    ).toEqual({ task_id: "task-1" });
  });
});
