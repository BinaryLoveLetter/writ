import { describe, expect, it } from "vitest";
import { authStatusFromResponse } from "../utils/authStoreData";

describe("authStoreData", () => {
  it("normalizes wrapped, flat and fallback auth status responses", () => {
    const status = {
      auth_required: true,
      authenticated: true,
      is_admin: true,
    };
    const fallback = {
      auth_required: true,
      authenticated: false,
      is_admin: false,
    };

    expect(authStatusFromResponse({ data: status }, fallback)).toBe(status);
    expect(authStatusFromResponse(status, fallback)).toBe(status);
    expect(authStatusFromResponse(null, fallback)).toBe(fallback);
  });
});
