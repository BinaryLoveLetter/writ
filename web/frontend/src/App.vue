<template>
  <div id="app">
    <ParticleBackground />
    <Toast />
    <div class="global-loading-bar" :class="{ active: globalLoading }"></div>

    <button
      class="hamburger-btn"
      :class="{ active: sidebarOpen }"
      aria-label="切换菜单"
      @click="sidebarOpen = !sidebarOpen"
    >
      <span class="hamburger-line"></span>
      <span class="hamburger-line"></span>
      <span class="hamburger-line"></span>
    </button>

    <div
      v-if="sidebarOpen"
      class="sidebar-overlay"
      @click="sidebarOpen = false"
    ></div>

    <AppSidebar
      :open="sidebarOpen"
      :is-admin="isAdmin"
      :is-dark="isDark"
      :show-back-btn="showBackBtn"
      @toggle-theme="toggleTheme"
      @back="router.back()"
    />

    <main class="main-content">
      <div v-if="hasError" class="error-boundary gothic-card">
        <div class="error-icon">⚠️</div>
        <h2>页面出现异常</h2>
        <p>{{ errorMsg }}</p>
        <button
          class="btn-gothic"
          aria-label="重试"
          @click="
            hasError = false;
            errorMsg = '';
          "
        >
          🔄 重试
        </button>
      </div>
      <router-view v-else v-slot="{ Component, route: matchedRoute }">
        <transition name="page-fade" mode="out-in" :duration="250">
          <component :is="Component" :key="matchedRoute.path" />
        </transition>
      </router-view>
    </main>

    <OnboardingTour />
    <ConfirmDialog />
  </div>
</template>

<script setup>
import ParticleBackground from "./components/ParticleBackground.vue";
import Toast from "./components/Toast.vue";
import OnboardingTour from "./components/OnboardingTour.vue";
import ConfirmDialog from "./components/ConfirmDialog.vue";
import AppSidebar from "./components/app/AppSidebar.vue";
import {
  ref,
  computed,
  provide,
  watch,
  onMounted,
  onUnmounted,
  onErrorCaptured,
} from "vue";
import { useRoute, useRouter } from "vue-router";
import { useToastStore } from "./stores/toast";
import { usePresetStore } from "./stores/preset";
import { useAuthStore } from "./stores/auth";

const route = useRoute();
const router = useRouter();
const toastStore = useToastStore();
const presetStore = usePresetStore();
const authStore = useAuthStore();
const globalLoading = ref(false);
const hasError = ref(false);
const errorMsg = ref("");
const isDark = ref(localStorage.getItem("theme") !== "light");
const sidebarOpen = ref(false);
const isAdmin = computed(() => authStore.isAdmin);

function toggleTheme() {
  isDark.value = !isDark.value;
  document.documentElement.setAttribute(
    "data-theme",
    isDark.value ? "dark" : "light",
  );
  localStorage.setItem("theme", isDark.value ? "dark" : "light");
}

function onLoadingChange(e) {
  globalLoading.value = e.detail;
}

onErrorCaptured((err) => {
  // 保留全局异常日志，便于定位渲染期错误。
  // eslint-disable-next-line no-console
  console.error("全局错误捕获:", err);
  hasError.value = true;
  errorMsg.value = err.message || "未知错误";
  toastStore.error("页面发生错误: " + errorMsg.value);
  return false;
});

onMounted(() => {
  window.addEventListener("loading-change", onLoadingChange);
  document.documentElement.setAttribute(
    "data-theme",
    isDark.value ? "dark" : "light",
  );
  presetStore.fetchAll().catch(() => {});
  authStore.fetchStatus().catch(() => {});
});

onUnmounted(() => {
  window.removeEventListener("loading-change", onLoadingChange);
});

const showBackBtn = computed(() => route.path !== "/");

watch(
  () => route.path,
  () => {
    sidebarOpen.value = false;
  },
);

provide("toast", (message, type = "info") => {
  toastStore.show(message, type);
});
</script>

<style scoped>
#app {
  min-height: 100vh;
  display: flex;
}

.main-content {
  flex: 1;
  margin-left: 100px;
  padding: 24px 32px;
  max-width: 1400px;
  width: calc(100% - 100px);
  box-sizing: border-box;
  min-height: 100vh;
}

.hamburger-btn {
  display: none;
}

.sidebar-overlay {
  display: none;
}

@media (max-width: 768px) {
  .main-content {
    margin-left: 0;
    width: 100%;
    padding: 12px;
    padding-top: 56px;
  }

  .global-loading-bar {
    left: 0;
  }

  .hamburger-btn {
    display: flex;
    position: fixed;
    top: 10px;
    left: 10px;
    z-index: 200;
    flex-direction: column;
    gap: 5px;
    padding: 8px;
    background: var(--bg-secondary);
    border: 1px solid var(--border-gold);
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.3s;
  }

  .hamburger-btn:hover {
    border-color: var(--gold-accent);
    background: rgba(212, 168, 67, 0.08);
  }

  .hamburger-line {
    display: block;
    width: 22px;
    height: 2px;
    background: var(--gold-accent);
    border-radius: 1px;
    transition: all 0.3s;
  }

  .hamburger-btn.active .hamburger-line:nth-child(1) {
    transform: rotate(45deg) translate(5px, 5px);
  }
  .hamburger-btn.active .hamburger-line:nth-child(2) {
    opacity: 0;
  }
  .hamburger-btn.active .hamburger-line:nth-child(3) {
    transform: rotate(-45deg) translate(5px, -5px);
  }

  .sidebar-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: rgba(0, 0, 0, 0.6);
    z-index: 99;
    backdrop-filter: blur(2px);
  }
}

.page-fade-enter-active,
.page-fade-leave-active {
  transition:
    opacity 0.25s ease,
    transform 0.25s ease;
}

.page-fade-enter-from {
  opacity: 0;
  transform: translateY(8px);
}

.page-fade-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

.error-boundary {
  text-align: center;
  padding: 80px 40px;
  max-width: 500px;
  margin: 80px auto;
}

.error-icon {
  font-size: 64px;
  margin-bottom: 20px;
}

.error-boundary h2 {
  color: var(--cinnabar-light);
  font-size: 22px;
  margin-bottom: 12px;
  letter-spacing: 2px;
}

.error-boundary p {
  color: var(--ink-light);
  font-size: 14px;
  margin-bottom: 24px;
  line-height: 1.6;
}

.global-loading-bar {
  position: fixed;
  top: 0;
  left: 100px;
  right: 0;
  height: 2px;
  z-index: 9999;
  background: transparent;
  overflow: hidden;
  pointer-events: none;
}

.global-loading-bar::after {
  content: "";
  display: block;
  width: 0;
  height: 100%;
  background: linear-gradient(
    90deg,
    var(--gold-accent),
    var(--cinnabar-light),
    var(--gold-shimmer)
  );
  transition: none;
}

.global-loading-bar.active::after {
  animation: loadingSlide 1.5s ease-in-out infinite;
}

@keyframes loadingSlide {
  0% {
    width: 0;
    margin-left: 0;
  }
  50% {
    width: 60%;
    margin-left: 20%;
  }
  100% {
    width: 0;
    margin-left: 100%;
  }
}
</style>
