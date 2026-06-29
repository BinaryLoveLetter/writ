<template>
  <aside class="sidebar" :class="{ open }">
    <div class="sidebar-ornament-top">
      <span class="ornament-left">❋</span>
      <span class="ornament-center">◈</span>
      <span class="ornament-right">❋</span>
    </div>

    <AppSidebarBrand />
    <AppSidebarNav :is-admin="isAdmin" />
    <AppSidebarFooter
      :is-dark="isDark"
      :show-back-btn="showBackBtn"
      @toggle-theme="$emit('toggle-theme')"
      @back="$emit('back')"
    />

    <div class="sidebar-ornament-bottom">
      <span class="ornament-left">❋</span>
      <span class="ornament-center">◈</span>
      <span class="ornament-right">❋</span>
    </div>
  </aside>
</template>

<script setup>
import AppSidebarBrand from "./AppSidebarBrand.vue";
import AppSidebarFooter from "./AppSidebarFooter.vue";
import AppSidebarNav from "./AppSidebarNav.vue";

defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  isAdmin: {
    type: Boolean,
    default: false,
  },
  isDark: {
    type: Boolean,
    default: true,
  },
  showBackBtn: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["toggle-theme", "back"]);
</script>

<style scoped>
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

@media (max-width: 768px) {
  .sidebar {
    width: 64px;
    transform: translateX(-100%);
    transition: transform 0.3s ease;
  }

  .sidebar.open {
    transform: translateX(0);
  }

  .sidebar-ornament-top,
  .sidebar-ornament-bottom {
    height: 20px;
  }
}
</style>
