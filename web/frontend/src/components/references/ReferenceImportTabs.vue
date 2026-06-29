<template>
  <div class="import-tabs">
    <button
      v-for="tab in tabs"
      :key="tab.value"
      :class="['tab-btn', { active: importTab === tab.value }]"
      @click="$emit('update:import-tab', tab.value)"
    >
      {{ tab.label }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  importTab: { type: String, default: "json" },
});

defineEmits(["update:import-tab"]);

const tabs = [
  { value: "json", label: "📋 JSON导入" },
  { value: "txt", label: "📄 批量上传" },
  { value: "single", label: "📑 单文件上传" },
  { value: "directory", label: "📂 目录导入" },
  { value: "links", label: "🔗 链接导入" },
];
</script>

<style scoped>
.import-tabs {
  display: flex;
  gap: 0;
  margin-bottom: 20px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  overflow: hidden;
}

.tab-btn {
  flex: 1;
  padding: 12px 20px;
  background: var(--bg-dark);
  border: none;
  color: var(--ink-light);
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.tab-btn:hover {
  background: rgba(194, 58, 43, 0.1);
  color: var(--paper-white);
}

.tab-btn.active {
  background: var(--cinnabar);
  color: var(--paper-white);
}
</style>
