import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { vi } from "vitest";
import DatabaseManager from "../views/DatabaseManager.vue";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  delete: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

vi.mock("../composables/useConfirm", () => ({
  useConfirm: () => ({
    confirm: vi.fn(() => Promise.resolve(true)),
  }),
}));

export const axios = mockAxios;

export function resetDatabaseManagerMocks() {
  setActivePinia(createPinia());
  vi.clearAllMocks();
}

export function queueDatabaseManagerInitialLoad() {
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

export function flushDatabaseManagerPromises() {
  return flushPromises();
}

export async function mountDatabaseManager() {
  const wrapper = mount(DatabaseManager);
  await flushDatabaseManagerPromises();
  return wrapper;
}

export async function mountDatabaseManagerAfterLoad() {
  queueDatabaseManagerInitialLoad();
  return mountDatabaseManager();
}
