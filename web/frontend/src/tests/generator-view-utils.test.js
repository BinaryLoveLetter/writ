import { describe, expect, it } from "vitest";
import { unwrapResponse } from "../utils/generatorView";

describe("generatorView utils", () => {
  it("re-exports generator response helpers", () => {
    expect(unwrapResponse({ data: { data: { ok: true } } })).toEqual({
      ok: true,
    });
  });
});
