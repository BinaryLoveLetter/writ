import { describe, expect, it } from "vitest";
import {
  referenceImportResponseData,
  responseData,
  responseDataFromPayload,
  uploadResultsFromResponse,
  uploadToastLevel,
  uploadToastMessage,
} from "../utils/referenceImport";

describe("referenceImport response utils", () => {
  it("normalizes upload responses for toast and result display", () => {
    const response = {
      data: {
        data: {
          message: "上传完成",
          fail_count: 1,
          results: [{ filename: "one.txt" }],
        },
      },
    };

    expect(referenceImportResponseData(response)).toEqual(response.data.data);
    expect(uploadToastMessage(referenceImportResponseData(response))).toBe(
      "上传完成",
    );
    expect(uploadToastLevel(referenceImportResponseData(response))).toBe(
      "warning",
    );
    expect(uploadResultsFromResponse(response)).toEqual([
      { filename: "one.txt" },
    ]);

    expect(responseData(response)).toEqual(response.data.data);
    expect(responseData({})).toEqual({});
    expect(responseDataFromPayload({ data: { message: "导入完成" } })).toEqual({
      message: "导入完成",
    });
    expect(responseDataFromPayload(null, { message: "默认" })).toEqual({
      message: "默认",
    });
    expect(uploadToastMessage({}, "完成")).toBe("完成");
    expect(uploadToastLevel({ fail_count: 0 })).toBe("success");
    expect(uploadResultsFromResponse({})).toEqual([]);
  });
});
