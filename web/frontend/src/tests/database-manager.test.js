import { describe, it, expect, beforeEach } from "vitest";
import {
  axios,
  mountDatabaseManagerAfterLoad,
  resetDatabaseManagerMocks,
} from "./database-manager-test-utils";

describe("DatabaseManager", () => {
  beforeEach(() => {
    resetDatabaseManagerMocks();
  });

  it("renders backup strategy and restore protection metadata", async () => {
    const wrapper = await mountDatabaseManagerAfterLoad();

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
