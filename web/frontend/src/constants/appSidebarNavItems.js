export const APP_SIDEBAR_NAV_ITEMS = [
  {
    to: "/",
    label: "书阁",
    icon: "🏯",
    ariaLabel: "书阁",
  },
  {
    id: "create-novel-btn",
    to: "/novels",
    label: "书卷",
    icon: "📚",
    ariaLabel: "书卷",
  },
  {
    to: "/references",
    label: "典籍",
    icon: "📖",
    ariaLabel: "典籍",
  },
  {
    id: "editor-link",
    to: "/editor",
    label: "砚台",
    icon: "✍️",
    ariaLabel: "砚台",
  },
  {
    id: "api-config-link",
    to: "/custom-api",
    label: "机关",
    icon: "⚙️",
    ariaLabel: "机关",
    adminOnly: true,
  },
  {
    id: "database-link",
    to: "/database",
    label: "藏经",
    icon: "🗄️",
    ariaLabel: "藏经",
    adminOnly: true,
  },
  {
    dividerBefore: true,
    to: "/help",
    label: "指南",
    icon: "📜",
    ariaLabel: "指南",
  },
];

export function visibleSidebarNavItems(isAdmin) {
  return APP_SIDEBAR_NAV_ITEMS.filter((item) => isAdmin || !item.adminOnly);
}
