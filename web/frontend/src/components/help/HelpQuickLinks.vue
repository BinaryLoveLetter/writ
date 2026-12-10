<template>
  <div class="help-footer gothic-card">
    <h3 class="cinnabar-text">🔗 快速入口</h3>
    <div class="quick-links">
      <router-link
        v-for="link in links"
        :key="link.to"
        :to="link.to"
        class="quick-link-item"
      >
        <span>{{ link.icon }}</span> {{ link.label }}
      </router-link>
    </div>
  </div>
</template>

<script setup>
const links = [
  { to: "/novels", icon: "📚", label: "创建书卷" },
  { to: "/references", icon: "📖", label: "典籍库" },
  { to: "/editor", icon: "✍️", label: "砚台" },
  { to: "/custom-api", icon: "⚙️", label: "机关术" },
];
</script>

<style scoped>
.help-footer {
  padding: 20px;
}

.help-footer h3 {
  margin: 0 0 16px;
  font-size: 16px;
  letter-spacing: 2px;
}

.quick-links {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.quick-link-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 12px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  color: var(--gold-light);
  text-decoration: none;
  font-size: 13px;
  letter-spacing: 1px;
  transition: all 0.3s;
}

.quick-link-item:hover {
  background: rgba(212, 168, 67, 0.08);
  border-color: var(--gold-accent);
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 768px) {
  .quick-links {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
