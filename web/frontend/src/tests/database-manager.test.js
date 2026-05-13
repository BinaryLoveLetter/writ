import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import { setActivePinia, createPinia } from "pinia";
import DatabaseManager from "../views/DatabaseManager.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

vi.mock("../composables/useConfirm", () => ({
  useConfirm: () => ({
    confirm: vi.fn(() => Promise.resolve(true)),
  }),
}));

import axios from "../utils/axios";

describe("DatabaseManager", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
  });

  function mockInitialLoad() {
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            db_path: "D:/data/novel_writer.db",
            db_size: 2048,
            table_count: 12,
            backup_count: 1,
            tables: ["novels", "chapters"],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: [
            {
              filename: "manual_backup.db",
              size: 1024,
              created_at: "2026-05-11T00:00:00",
            },
          ],
        },
      })
      .mockResolvedValueOnce({
        data: {
          data: {
            backup_dir: "D:/data/backups",
            backup_count: 1,
            total_backup_size: 1024,
            latest_backup: { filename: "manual_backup.db" },
            restore_protection: { enabled: true },
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          success: true,
          data: {
            enabled: true,
            frequency: "daily",
            time: "02:00",
            retention_days: 30,
          },
        },
      });
  }

  it("renders backup strategy and restore protection metadata", async () => {
    mockInitialLoad();

    const wrapper = mount(DatabaseManager);
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith("/database/backup-strategy");
    expect(wrapper.get('[data-testid="backup-strategy"]').text()).toContain(
      "恢复前自动二次备份",
    );
    expect(wrapper.get('[data-testid="backup-strategy"]').text()).toContain(
      "manual_backup.db",
    );
    expect(wrapper.text()).toContain("1 KB");
  });
});
