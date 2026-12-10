import { describe, expect, it, vi } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useDatabaseStore } from "../stores/database";

describe("Database Store", () => {
  setupPiniaStoreTest();

  it("loads database info, backups and backup strategy", async () => {
    const info = { database_size: 1024, database_path: "local.db" };
    const backups = [{ filename: "backup-a.db", size: 512 }];
    const strategy = { retention_days: 7, max_backups: 10 };

    queueStoreGetResponse(info);
    queueStoreGetResponse(backups);
    queueStoreGetResponse(strategy);

    const store = useDatabaseStore();
    await store.fetchInfo();
    await store.fetchBackups();
    const strategyResult = await store.fetchBackupStrategy();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenNthCalledWith(1, "/database/info");
    expect(axios.get).toHaveBeenNthCalledWith(2, "/database/backups");
    expect(axios.get).toHaveBeenNthCalledWith(3, "/database/backup-strategy");
    expect(store.info).toEqual(info);
    expect(store.backups).toEqual(backups);
    expect(store.backupStrategy).toEqual(strategy);
    expect(strategyResult).toEqual(strategy);
    expect(store.loading).toBe(false);
  });

  it("uses flat backup responses and clears backups on load failure", async () => {
    const backups = [{ filename: "flat-backup.db", size: 256 }];
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: backups });

    const store = useDatabaseStore();
    await store.fetchBackups();
    expect(store.backups).toEqual(backups);

    const consoleError = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});
    axios.get.mockRejectedValueOnce(new Error("load failed"));
    await store.fetchBackups();
    expect(store.backups).toEqual([]);
    consoleError.mockRestore();
  });
});
