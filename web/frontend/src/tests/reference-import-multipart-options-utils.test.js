import { describe, expect, it } from "vitest";
import { multipartUploadOptions } from "../utils/referenceImport";

describe("referenceImport multipart options utils", () => {
  it("builds multipart upload options with extra axios settings", () => {
    expect(multipartUploadOptions()).toEqual({
      headers: { "Content-Type": "multipart/form-data" },
    });

    expect(multipartUploadOptions({ timeout: 300000 })).toEqual({
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 300000,
    });
  });
});
