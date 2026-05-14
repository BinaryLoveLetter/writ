import { createRouter, createWebHistory } from "vue-router";

const routes = [
  {
    path: "/",
    name: "dashboard",
    component: () => import("../views/Dashboard.vue"),
    meta: { title: "书阁" },
  },
  {
    path: "/novels",
    name: "novels",
    component: () => import("../views/Novels.vue"),
    meta: { title: "小说管理" },
  },
  {
    path: "/novels/:id",
    name: "novel-detail",
    component: () => import("../views/NovelDetail.vue"),
    meta: { title: "小说详情" },
  },
  {
    path: "/characters",
    name: "characters",
    component: () => import("../views/Characters.vue"),
    meta: { title: "角色管理" },
  },
  {
    path: "/references",
    name: "references",
    component: () => import("../views/References.vue"),
    meta: { title: "参考资料" },
  },
  {
    path: "/editor",
    name: "editor",
    component: () => import("../views/Editor.vue"),
    meta: { title: "编辑器" },
  },
  {
    path: "/batches",
    name: "batches",
    component: () => import("../views/BatchGeneration.vue"),
    meta: { title: "批量生成" },
  },
  {
    path: "/custom-api",
    name: "custom-api",
    component: () => import("../views/CustomAPI.vue"),
    meta: { title: "API配置" },
  },
  {
    path: "/database",
    name: "database",
    component: () => import("../views/DatabaseManager.vue"),
    meta: { title: "数据库管理" },
  },
  {
    path: "/help",
    name: "help",
    component: () => import("../views/Help.vue"),
    meta: { title: "帮助" },
  },
  {
    path: "/:pathMatch(.*)*",
    name: "not-found",
    component: () => import("../views/NotFound.vue"),
    meta: { title: "页面未找到" },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || "天章云锦"} - 天章云锦`;
  next();
});

export default router;
