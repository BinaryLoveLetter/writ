<template>
  <div v-if="groups.length === 0" class="dupe-empty">
    🎉 未发现重复小说，典籍库非常整洁！
  </div>

  <div v-else class="dupe-groups">
    <div
      v-for="(group, groupIndex) in groups"
      :key="groupIndex"
      class="dupe-group"
    >
      <div class="dupe-group-header" :class="group.match_type">
        <span v-if="group.match_type === 'content_exact'">
          🔴 内容完全相同
        </span>
        <span v-else-if="group.match_type === 'title_exact'">
          🟠 标题完全相同
        </span>
        <span v-else-if="group.match_type === 'content_similar'">
          🟡 内容相似 ({{ (group.similarity * 100).toFixed(0) }}%)
        </span>
        <span v-else>
          🔵 标题相似 ({{ (group.similarity * 100).toFixed(0) }}%)
        </span>
        <span class="dupe-group-title">{{ group.normalized_title }}</span>
      </div>
      <div v-if="group.match_detail" class="dupe-match-detail">
        {{ group.match_detail }}
      </div>
      <div v-if="group.content_preview" class="dupe-content-preview">
        「{{ group.content_preview }}...」
      </div>
      <div
        v-for="item in group.items"
        :key="item.id"
        class="dupe-item"
        :class="{ selected: selectedIds.includes(item.id) }"
      >
        <label class="dupe-item-label">
          <input
            type="checkbox"
            :checked="selectedIds.includes(item.id)"
            @change="$emit('toggle-selection', item.id)"
          />
          <span class="dupe-item-info">
            <strong>{{ item.title }}</strong>
            <span class="dupe-item-meta">
              {{ item.author || "匿名" }} · {{ formatWordCount(item) }}
            </span>
          </span>
        </label>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  groups: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
});

defineEmits(["toggle-selection"]);

function formatWordCount(item) {
  return item.word_count
    ? `${(item.word_count / 10000).toFixed(1)}万字`
    : "未知";
}
</script>

<style scoped>
.dupe-empty {
  text-align: center;
  padding: 40px;
  font-size: 16px;
  color: var(--jade-light);
}

.dupe-groups {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dupe-group {
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  overflow: hidden;
}

.dupe-group-header {
  display: flex;
  justify-content: space-between;
  padding: 10px 12px;
  font-size: 13px;
  font-weight: bold;
}

.dupe-group-header.exact {
  background: rgba(244, 67, 54, 0.12);
  color: #ff8a80;
}

.dupe-group-header.fuzzy {
  background: rgba(255, 193, 7, 0.12);
  color: var(--gold-light);
}

.dupe-group-header.content_exact {
  background: rgba(244, 67, 54, 0.12);
  color: #ff8a80;
}

.dupe-group-header.title_exact {
  background: rgba(255, 152, 0, 0.12);
  color: #ffb74d;
}

.dupe-group-header.content_similar {
  background: rgba(255, 193, 7, 0.12);
  color: var(--gold-light);
}

.dupe-group-header.title_fuzzy {
  background: rgba(33, 150, 243, 0.12);
  color: #64b5f6;
}

.dupe-match-detail {
  padding: 8px 12px;
  color: var(--ink-light);
  font-size: 12px;
  background: rgba(0, 0, 0, 0.15);
}

.dupe-content-preview {
  padding: 8px 12px;
  color: var(--ink-medium);
  font-size: 12px;
  font-style: italic;
  background: rgba(0, 0, 0, 0.1);
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.dupe-group-title {
  color: var(--ink-light);
  font-weight: normal;
}

.dupe-item {
  padding: 10px 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.dupe-item.selected {
  background: rgba(244, 67, 54, 0.08);
}

.dupe-item-label {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}

.dupe-item-label input[type="checkbox"] {
  width: 16px;
  height: 16px;
  accent-color: var(--cinnabar);
}

.dupe-item-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.dupe-item-info strong {
  color: var(--paper-white);
  font-size: 14px;
}

.dupe-item-meta {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
