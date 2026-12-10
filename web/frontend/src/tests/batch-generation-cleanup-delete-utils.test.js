import { describe, expect, it } from "vitest";
import {
  batchCleanupMessage,
  batchCleanupPayload,
  batchDeleteSucceeded,
} from "../utils/batchGenerationView";

describe("batchGenerationView cleanup and delete utils", () => {
  it("builds cleanup payloads and delete results", () => {
    expect(batchCleanupPayload(8)).toEqual({ keep_latest_terminal: 8 });
    expect(batchCleanupMessage({ deleted_count: 4 })).toBe(
      "已清理 4 个历史批次",
    );
    expect(batchDeleteSucceeded({ data: { deleted: true } })).toBe(true);
    expect(batchDeleteSucceeded({ data: { deleted: false } })).toBe(false);
  });
});
