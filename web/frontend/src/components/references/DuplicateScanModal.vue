<template>
  <div
    v-if="show"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card dupe-modal"
      role="dialog"
      aria-modal="true"
      aria-label="查重扫描"
    >
      <div class="preview-header">
        <h3>🔍 重复扫描结果</h3>
        <button class="close-btn" aria-label="关闭" @click="$emit('close')">
          ×
        </button>
      </div>

      <div v-if="dupeStats" class="dupe-stats">
        <span>📚 总计 {{ dupeStats.total_refs }} 部</span>
        <span>🔴 内容完全相同 {{ dupeStats.content_exact_groups }} 组</span>
        <span>🟠 标题完全相同 {{ dupeStats.title_exact_groups }} 组</span>
        <span>🟡 内容相似 {{ dupeStats.content_similar_groups }} 组</span>
        <span>🔵 标题相似 {{ dupeStats.title_fuzzy_groups }} 组</span>
        <span>🗑️ 可删除 {{ dupeStats.total_removable }} 条</span>
      </div>

      <DuplicateGroupList
        :groups="dupeGroups"
        :selected-ids="selectedIds"
        @toggle-selection="$emit('toggle-selection', $event)"
      />

      <div v-if="selectedIds.length > 0" class="dupe-actions">
        <span class="dupe-selected-count">
          已选 {{ selectedIds.length }} 条待删除
        </span>
        <button
          class="btn-gothic delete-button"
          @click="$emit('remove-selected')"
        >
          🗑️ 删除选中 ({{ selectedIds.length }})
        </button>
        <button class="btn-gothic cancel-button" @click="$emit('close')">
          取消
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import DuplicateGroupList from "./DuplicateGroupList.vue";

defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  dupeStats: {
    type: Object,
    default: null,
  },
  dupeGroups: {
    type: Array,
    default: () => [],
  },
  selectedIds: {
    type: Array,
    default: () => [],
  },
});

defineEmits(["close", "toggle-selection", "remove-selected"]);
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 700px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-gold);
  flex-shrink: 0;
}

.preview-header h3 {
  color: var(--cinnabar);
  margin: 0;
  letter-spacing: 1px;
  font-size: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.dupe-modal {
  max-width: 750px;
  max-height: 85vh;
}

.dupe-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--ink-light);
}

.dupe-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border-gold);
}

.dupe-selected-count {
  color: var(--ink-light);
  font-size: 13px;
  margin-right: auto;
}

.delete-button {
  border-color: #f44336;
  color: #f44336;
}

.cancel-button {
  border-color: var(--ink-medium);
}
</style>
