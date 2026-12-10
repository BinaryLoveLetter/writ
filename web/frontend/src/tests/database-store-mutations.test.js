import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreDeleteResponse,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useDatabaseStore } from "../stores/database";

describe("Database Store mutations", () => {
  setupPiniaStoreTest();

  it("creates backups and refreshes backup list", async () => {
    const axios = getStoreAxios();
    const store = useDatabaseStore();

    axios.post.mockResolvedValueOnce({
      data: { success: true, backup_name: "manual.db" },
    });
    queueStoreGetResponse([{ filename: "manual.db" }]);

    await expect(store.createBackup("manual.db")).resolves.toEqual({
      success: true,
      backup_name: "manual.db",
    });
    expect(axios.post).toHaveBeenCalledWith("/database/backup", {
      backup_name: "manual.db",
    });
    expect(store.backups).toEqual([{ filename: "manual.db" }]);
  });

  it("restores backups without changing request contracts", async () => {
    const axios = getStoreAxios();
    const store = useDatabaseStore();

    axios.post.mockResolvedValueOnce({ data: { success: true } });
    await store.restoreBackup("manual.db");

    expect(axios.post).toHaveBeenCalledWith("/database/restore", {
      backup_name: "manual.db",
    });
  });

  it("deletes backups and removes them from state", async () => {
    const axios = getStoreAxios();
    const store = useDatabaseStore();

    store.backups = [{ filename: "manual.db" }, { filename: "keep.db" }];
    queueStoreDeleteResponse();
    await store.deleteBackup("manual.db");

    expect(axios.delete).toHaveBeenCalledWith("/database/backup/manual.db");
    expect(store.backups).toEqual([{ filename: "keep.db" }]);
  });
});
