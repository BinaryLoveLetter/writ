import { describe, expect, it } from "vitest";
import { visibleSidebarNavItems } from "../constants/appSidebarNavItems";

describe("appSidebarNavItems", () => {
  it("keeps the public navigation order and route targets stable", () => {
    expect(
      visibleSidebarNavItems(false).map(({ id, label, to }) => ({
        id,
        label,
        to,
      })),
    ).toEqual([
      { id: undefined, label: "书阁", to: "/" },
      { id: "create-novel-btn", label: "书卷", to: "/novels" },
      { id: undefined, label: "典籍", to: "/references" },
      { id: "editor-link", label: "砚台", to: "/editor" },
      { id: undefined, label: "指南", to: "/help" },
    ]);
  });

  it("only exposes maintenance navigation entries to admins", () => {
    expect(visibleSidebarNavItems(false).some((item) => item.adminOnly)).toBe(
      false,
    );
    expect(visibleSidebarNavItems(true).map((item) => item.id)).toContain(
      "api-config-link",
    );
    expect(visibleSidebarNavItems(true).map((item) => item.id)).toContain(
      "database-link",
    );
  });
});
