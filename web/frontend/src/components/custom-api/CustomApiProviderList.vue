<template>
  <div class="providers-list gothic-card">
    <h3 class="cinnabar-text">📋 支持的提供商</h3>

    <div v-if="loading" class="loading-small">
      <div class="loading-gothic"></div>
    </div>

    <div v-else class="provider-grid">
      <div
        v-for="provider in providers"
        :key="provider.id"
        class="provider-item"
        @click="$emit('select-provider', provider)"
      >
        <div class="provider-icon">{{ getProviderIcon(provider.id) }}</div>
        <div class="provider-info">
          <h4>{{ provider.name }}</h4>
          <p class="provider-url">{{ provider.url || "自定义URL" }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
  providers: {
    type: Array,
    required: true,
  },
});

defineEmits(["select-provider"]);

function getProviderIcon(id) {
  const icons = {
    openai: "🟢",
    anthropic: "🔴",
    deepseek: "🔵",
    minimax: "🟡",
    dashscope: "🟠",
    siliconflow: "⚪",
    zhipu: "🟣",
    moonshot: "🌙",
    custom: "⚙️",
  };
  return icons[id] || "❓";
}
</script>

<style scoped>
.providers-list {
  height: fit-content;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
  margin-bottom: 20px;
}

.loading-small {
  display: flex;
  justify-content: center;
  padding: 20px;
}

.provider-grid {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.provider-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.provider-item:hover {
  background: var(--bg-secondary);
  border-color: var(--border-gold);
  transform: translateX(5px);
}

.provider-icon {
  font-size: 24px;
}

.provider-info h4 {
  color: var(--paper-white);
  font-size: 14px;
  margin-bottom: 4px;
}

.provider-url {
  color: var(--ink-medium);
  font-size: 11px;
  word-break: break-all;
}
</style>
