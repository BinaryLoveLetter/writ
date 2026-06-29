import { describe, expect, it } from "vitest";
import {
  databaseInfoFromResponse,
  databaseResponseData,
} from "../utils/databaseManagerView";

describe("databaseManagerView", () => {
  it("normalizes database response payloads", () => {
    expect(databaseResponseData({ data: { ok: true } })).toEqual({ ok: true });
    expect(databaseResponseData({ ok: true })).toEqual({ ok: true });
    expect(databaseResponseData(null, { fallback: true })).toEqual({
      fallback: true,
    });
    expect(databaseInfoFromResponse({ data: { size: 1024 } })).toEqual({
      size: 1024,
    });
  });
});
