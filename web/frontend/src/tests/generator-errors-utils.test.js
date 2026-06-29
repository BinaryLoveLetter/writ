import { describe, expect, it } from "vitest";
import { readableGeneratorError } from "../utils/generatorErrors";

describe("generatorErrors utils", () => {
  it("includes backend detail, status and advice for response errors", () => {
    expect(
      readableGeneratorError("启动生成", {
        response: {
          status: 422,
          data: { detail: "total_chapters 必须大于 0" },
        },
      }),
    ).toBe(
      "启动生成失败（HTTP 422）：total_chapters 必须大于 0：请求参数未通过校验，请检查生成配置。",
    );
  });

  it("formats validation detail arrays", () => {
    expect(
      readableGeneratorError("启动生成", {
        response: {
          status: 400,
          data: {
            detail: [{ msg: "章节数超出范围" }, { message: "字数过低" }],
          },
        },
      }),
    ).toContain("章节数超出范围；字数过低");
  });

  it("explains missing backend responses", () => {
    expect(readableGeneratorError("断点续传", { request: {} })).toBe(
      "断点续传失败：没有收到后端响应，请确认本地服务正在运行、网络未断开。",
    );
  });
});
