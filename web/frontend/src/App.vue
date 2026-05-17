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

    <aside class="sidebar" :class="{ open: sidebarOpen }">
      <div class="sidebar-ornament-top">
        <span class="ornament-left">❋</span>
        <span class="ornament-center">◈</span>
        <span class="ornament-right">❋</span>
      </div>

      <div class="sidebar-logo">
        <div class="logo-seal-wrapper">
          <div class="logo-seal">墨</div>
          <div class="seal-glow"></div>
        </div>
        <div class="logo-text gold-text">墨韵阁</div>
        <div class="logo-subtitle">御殿金銮</div>
        <div class="logo-divider">
          <span class="divider-line"></span>
          <span class="divider-diamond">◆</span>
          <span class="divider-line"></span>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          to="/"
          class="nav-item"
          active-class="active"
          aria-label="书阁"
        >
          <span class="nav-icon" role="img" aria-hidden="true">🏯</span>
          <span class="nav-label">书阁</span>
          <span class="nav-indicator"></span>
        </router-link>
        <router-link
          id="create-novel-btn"
          to="/novels"
          class="nav-item"
          active-class="active"
          aria-label="书卷"
        >
          <span class="nav-icon" role="img" aria-hidden="true">📚</span>
          <span class="nav-label">书卷</span>
          <span class="nav-indicator"></span>
        </router-link>
        <router-link
          to="/references"
          class="nav-item"
          active-class="active"
          aria-label="典籍"
        >
          <span class="nav-icon" role="img" aria-hidden="true">📖</span>
          <span class="nav-label">典籍</span>
          <span class="nav-indicator"></span>
        </router-link>
        <router-link
          id="editor-link"
          to="/editor"
          class="nav-item"
          active-class="active"
          aria-label="砚台"
        >
          <span class="nav-icon" role="img" aria-hidden="true">✍️</span>
          <span class="nav-label">砚台</span>
          <span class="nav-indicator"></span>
        </router-link>
        <router-link
          v-if="isAdmin"
          id="api-config-link"
          to="/custom-api"
          class="nav-item"
          active-class="active"
          aria-label="机关"
        >
          <span class="nav-icon" role="img" aria-hidden="true">⚙️</span>
          <span class="nav-label">机关</span>
          <span class="nav-indicator"></span>
        </router-link>
        <router-link
          v-if="isAdmin"
          id="database-link"
          to="/database"
          class="nav-item"
          active-class="active"
          aria-label="藏经"
        >
          <span class="nav-icon" role="img" aria-hidden="true">🗄️</span>
          <span class="nav-label">藏经</span>
          <span class="nav-indicator"></span>
        </router-link>
        <div class="nav-divider"></div>
        <router-link
          to="/help"
          class="nav-item"
          active-class="active"
          aria-label="指南"
        >
          <span class="nav-icon" role="img" aria-hidden="true">📜</span>
          <span class="nav-label">指南</span>
          <span class="nav-indicator"></span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <button
          class="btn-theme"
          :title="isDark ? '切换亮色' : '切换暗色'"
          aria-label="切换主题"
          @click="toggleTheme"
        >
          {{ isDark ? "☀️" : "🌙" }}
        </button>
        <button
          v-if="showBackBtn"
          class="btn-back"
          aria-label="返回"
          @click="$router.back()"
        >
          <span class="back-arrow">◂</span> 返回
        </button>
      </div>

      <div class="sidebar-ornament-bottom">
        <span class="ornament-left">❋</span>
        <span class="ornament-center">◈</span>
        <span class="ornament-right">❋</span>
      </div>
    </aside>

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
      <router-view v-else v-slot="{ Component, route }">
        <transition name="page-fade" mode="out-in" :duration="250">
          <component :is="Component" :key="route.path" />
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
import {
  ref,
  computed,
  provide,
  watch,
  onMounted,
  onUnmounted,
  onErrorCaptured,
} from "vue";
import { useRoute } from "vue-router";
import { useToastStore } from "./stores/toast";
import { usePresetStore } from "./stores/preset";
import { useAuthStore } from "./stores/auth";

const route = useRoute();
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

.sidebar {
  width: 100px;
  background: linear-gradient(
    180deg,
    #0a0806 0%,
    #100d09 30%,
    #0f0c08 70%,
    #0a0806 100%
  );
  border-right: 1px solid var(--border-gold);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0;
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
  box-shadow:
    4px 0 20px rgba(0, 0, 0, 0.5),
    1px 0 0 rgba(212, 168, 67, 0.05);
}

.sidebar::before {
  content: "";
  position: absolute;
  top: 0;
  right: -1px;
  bottom: 0;
  width: 1px;
  background: linear-gradient(
    180deg,
    var(--gold-dark),
    transparent 20%,
    transparent 80%,
    var(--gold-dark)
  );
  opacity: 0.3;
}

.sidebar-ornament-top,
.sidebar-ornament-bottom {
  width: 100%;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-shrink: 0;
  position: relative;
}

.sidebar-ornament-top {
  background: linear-gradient(180deg, rgba(212, 168, 67, 0.08), transparent);
  border-bottom: 1px solid var(--border-ink);
}

.sidebar-ornament-top::after {
  content: "";
  position: absolute;
  bottom: 0;
  left: 10%;
  right: 10%;
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--gold-accent),
    transparent
  );
  opacity: 0.4;
}

.sidebar-ornament-bottom {
  position: absolute;
  bottom: 0;
  left: 0;
  background: linear-gradient(0deg, rgba(194, 58, 43, 0.06), transparent);
  border-top: 1px solid var(--border-ink);
}

.ornament-left,
.ornament-right {
  color: var(--gold-dark);
  font-size: 8px;
  opacity: 0.5;
}

.ornament-center {
  color: var(--gold-accent);
  font-size: 10px;
  text-shadow: 0 0 8px rgba(212, 168, 67, 0.4);
  animation: goldShimmer 3s ease-in-out infinite;
}

@keyframes goldShimmer {
  0%,
  100% {
    opacity: 0.5;
  }
  50% {
    opacity: 1;
  }
}

.sidebar-logo {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin: 12px 0 8px;
  width: 100%;
}

.logo-seal-wrapper {
  position: relative;
  margin-bottom: 6px;
}

.logo-seal {
  width: 52px;
  height: 52px;
  border: 2px solid var(--cinnabar);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  color: var(--cinnabar-light);
  font-weight: 900;
  font-family: "Noto Serif SC", serif;
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.12),
    rgba(194, 58, 43, 0.04)
  );
  position: relative;
  z-index: 1;
  animation: sealPulse 4s ease-in-out infinite;
}

.seal-glow {
  position: absolute;
  top: -4px;
  left: -4px;
  right: -4px;
  bottom: -4px;
  border: 1px solid rgba(194, 58, 43, 0.15);
  border-radius: 8px;
  animation: sealPulse 4s ease-in-out infinite;
  animation-delay: 0.5s;
}

@keyframes sealPulse {
  0%,
  100% {
    box-shadow: 0 0 8px rgba(194, 58, 43, 0.15);
    opacity: 0.6;
  }
  50% {
    box-shadow:
      0 0 24px rgba(194, 58, 43, 0.4),
      0 0 48px rgba(194, 58, 43, 0.1);
    opacity: 1;
  }
}

.logo-text {
  font-size: 14px;
  margin-top: 4px;
  letter-spacing: 4px;
  font-weight: 700;
}

.logo-subtitle {
  font-size: 9px;
  color: var(--gold-dark);
  letter-spacing: 2px;
  margin-top: 2px;
  opacity: 0.6;
}

.logo-divider {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 10px;
  width: 80%;
}

.divider-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--border-gold),
    transparent
  );
}

.divider-diamond {
  color: var(--gold-accent);
  font-size: 8px;
  text-shadow: 0 0 6px rgba(212, 168, 67, 0.4);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  padding: 0 8px;
  flex: 1;
}

.nav-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 14px 4px 10px;
  color: var(--ink-light);
  text-decoration: none;
  border-radius: 6px;
  transition: all 0.3s ease;
  font-size: 10px;
  position: relative;
  border-left: 2px solid transparent;
}

.nav-item::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, rgba(212, 168, 67, 0.08), transparent);
  border-radius: 6px;
  opacity: 0;
  transition: opacity 0.3s;
}

.nav-item:hover {
  color: var(--gold-light);
  border-left-color: var(--gold-dark);
}

.nav-item:hover::before {
  opacity: 1;
}

.nav-item.active {
  color: var(--gold-accent);
  border-left-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: inset 0 0 16px rgba(212, 168, 67, 0.05);
}

.nav-item.active::before {
  opacity: 1;
}

.nav-indicator {
  width: 0;
  height: 2px;
  background: linear-gradient(90deg, var(--gold-accent), var(--cinnabar));
  border-radius: 1px;
  transition: width 0.3s ease;
}

.nav-item.active .nav-indicator {
  width: 24px;
}

.nav-icon {
  font-size: 22px;
  position: relative;
  z-index: 1;
  transition: transform 0.3s;
}

.nav-item:hover .nav-icon {
  transform: scale(1.15);
}

.nav-item.active .nav-icon {
  animation: floatUp 3s ease-in-out infinite;
}

@keyframes floatUp {
  0% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-2px);
  }
  100% {
    transform: translateY(0);
  }
}

.nav-label {
  font-size: 10px;
  white-space: nowrap;
  letter-spacing: 2px;
  position: relative;
  z-index: 1;
}

.nav-divider {
  width: 60%;
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--border-gold),
    transparent
  );
  margin: 4px auto;
}

.sidebar-footer {
  padding: 10px 8px;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.btn-theme {
  background: none;
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  padding: 6px 10px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
  transition: all 0.3s;
  width: 100%;
}

.btn-theme:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.06);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.1);
}

.btn-back {
  background: none;
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  padding: 8px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 11px;
  font-family: var(--font-primary);
  transition: all 0.3s;
  width: 100%;
  letter-spacing: 1px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.btn-back:hover {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.06);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.1);
}

.back-arrow {
  font-size: 14px;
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

@media (max-width: 768px) {
  .sidebar {
    width: 64px;
    transform: translateX(-100%);
    transition: transform 0.3s ease;
  }
  .sidebar.open {
    transform: translateX(0);
  }
  .main-content {
    margin-left: 0;
    width: 100%;
    padding: 12px;
    padding-top: 56px;
  }
  .nav-label {
    display: none;
  }
  .nav-indicator {
    display: none;
  }
  .logo-text {
    display: none;
  }
  .logo-subtitle {
    display: none;
  }
  .logo-divider {
    display: none;
  }
  .logo-seal {
    width: 40px;
    height: 40px;
    font-size: 20px;
  }
  .sidebar-ornament-top,
  .sidebar-ornament-bottom {
    height: 20px;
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

.hamburger-btn {
  display: none;
}

.sidebar-overlay {
  display: none;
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
