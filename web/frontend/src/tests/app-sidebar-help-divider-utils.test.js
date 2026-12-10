import { describe, expect, it } from "vitest";
import { APP_SIDEBAR_NAV_ITEMS } from "../constants/appSidebarNavItems";

describe("appSidebarNavItems help divider", () => {
  it("keeps the help entry visually separated from primary navigation", () => {
    const helpItem = APP_SIDEBAR_NAV_ITEMS.find((item) => item.to === "/help");

    expect(helpItem).toMatchObject({
      label: "指南",
      dividerBefore: true,
    });
  });
});
