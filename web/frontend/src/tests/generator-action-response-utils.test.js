import { describe, expect, it } from "vitest";
import { unwrapResponse } from "../utils/generatorActions";

describe("generatorActions response utils", () => {
  it("unwraps common API response shapes", () => {
    expect(unwrapResponse({ data: { data: { ok: true } } })).toEqual({
      ok: true,
    });
    expect(unwrapResponse({ data: { ok: true } })).toEqual({ ok: true });
    expect(unwrapResponse(null)).toEqual({});
  });
});
