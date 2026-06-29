import { describe, expect, it } from "vitest";
import {
  buildDirectoryImportPayload,
  buildLinksImportPayload,
  parseLinkUrls,
} from "../utils/referenceImport";

describe("referenceImport payload utils", () => {
  it("parses links and builds directory import payloads", () => {
    expect(parseLinkUrls(" https://a.test/book \n\nhttps://b.test ")).toEqual([
      "https://a.test/book",
      "https://b.test",
    ]);

    expect(
      buildDirectoryImportPayload({
        directoryPath: "  D:/books  ",
        recursive: true,
        autoAnalyze: false,
        maxFiles: 20,
      }),
    ).toEqual({
      directory: "D:/books",
      recursive: true,
      auto_analyze: false,
      max_files: 20,
    });

    expect(buildLinksImportPayload(["https://a.test/book"], true)).toEqual({
      urls: ["https://a.test/book"],
      auto_analyze: true,
    });
  });
});
