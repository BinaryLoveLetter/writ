<template>
  <nav class="sidebar-nav">
    <template v-for="item in items" :key="item.to">
      <div v-if="item.dividerBefore" class="nav-divider"></div>
      <router-link
        :id="item.id"
        :to="item.to"
        class="nav-item"
        active-class="active"
        :aria-label="item.ariaLabel"
      >
        <span class="nav-icon" role="img" aria-hidden="true">
          {{ item.icon }}
        </span>
        <span class="nav-label">{{ item.label }}</span>
        <span class="nav-indicator"></span>
      </router-link>
    </template>
  </nav>
</template>

<script setup>
import { computed } from "vue";
import { visibleSidebarNavItems } from "../../constants/appSidebarNavItems";

const props = defineProps({
  isAdmin: {
    type: Boolean,
    default: false,
  },
});

const items = computed(() => visibleSidebarNavItems(props.isAdmin));
</script>

<style scoped>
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

@media (max-width: 768px) {
  .nav-label,
  .nav-indicator {
    display: none;
  }
}
</style>
