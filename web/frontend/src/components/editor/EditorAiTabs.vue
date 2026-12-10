<template>
  <div class="ai-tabs">
    <button
      v-for="tab in tabs"
      :key="tab.key"
      class="ai-tab"
      :class="{ active: activeTab === tab.key }"
      @click="$emit('select-tab', tab.key)"
    >
      {{ tab.label }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  activeTab: {
    type: String,
    required: true,
  },
  tabs: {
    type: Array,
    required: true,
  },
});

defineEmits(["select-tab"]);
</script>

<style scoped>
.ai-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #333);
  padding-bottom: 8px;
}

.ai-tab {
  flex: 1;
  padding: 6px 8px;
  font-size: 12px;
  background: transparent;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-secondary, #aaa);
  cursor: pointer;
  transition: all 0.2s;
}

.ai-tab.active {
  background: var(--accent-color, #8b0000);
  color: #fff;
  border-color: var(--accent-color, #8b0000);
}
</style>
