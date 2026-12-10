import { describe, expect, it } from "vitest";
import {
  exportPayload,
  exportStatusMessage,
  prefixedErrorMessage,
  responseErrorDetail,
} from "../utils/narrativeDiagnosticsView";

describe("narrativeDiagnosticsView export utils", () => {
  it("builds prefixed error messages from API details or fallbacks", () => {
    expect(
      responseErrorDetail({ response: { data: { detail: "权限不足" } } }),
    ).toBe("权限不足");
    expect(responseErrorDetail({ message: "network failed" })).toBe(
      "network failed",
    );
    expect(prefixedErrorMessage("导出失败", {}, "未知错误")).toBe(
      "导出失败: 未知错误",
    );
  });

  it("normalizes export payloads and status messages", () => {
    expect(
      exportPayload(
        {
          data: {
            content: "report",
            content_type: "text/markdown",
            filename: "audit.md",
            format: "markdown",
          },
        },
        "md",
        "fallback.md",
      ),
    ).toEqual({
      content: "report",
      contentType: "text/markdown",
      filename: "audit.md",
      format: "markdown",
    });

    expect(exportPayload({}, "json", "fallback.json")).toEqual({
      content: "",
      contentType: "text/plain",
      filename: "fallback.json",
      format: "json",
    });

    expect(
      exportStatusMessage({
        downloaded: true,
        format: "markdown",
        prefix: "exported",
        unavailableSuffix: "; copy from response",
      }),
    ).toBe("exported markdown");
    expect(
      exportStatusMessage({
        downloaded: false,
        format: "json",
        prefix: "已导出",
        unavailableSuffix: "，请从响应内容复制",
      }),
    ).toBe("已导出 json，请从响应内容复制");
  });
});
