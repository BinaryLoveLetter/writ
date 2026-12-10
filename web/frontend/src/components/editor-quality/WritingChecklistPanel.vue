<template>
  <div class="checklist-section">
    <h4>📋 写作Checklist</h4>
    <div class="checklist-actions">
      <button
        class="btn-gothic btn-small"
        aria-label="生成Checklist"
        @click="$emit('generate-checklist')"
      >
        生成
      </button>
      <button
        class="btn-gothic btn-small"
        aria-label="检查完成度"
        @click="$emit('check-checklist')"
      >
        检查
      </button>
    </div>
    <div v-if="writingChecklist.length > 0" class="checklist-items">
      <div
        v-for="(item, index) in writingChecklist"
        :key="index"
        class="checklist-item"
        :class="{ 'item-done': item.status === 'completed' }"
      >
        <span class="checklist-checkbox">
          {{ item.status === "completed" ? "✅" : "⬜" }}
        </span>
        <span class="checklist-priority" :class="'priority-' + item.priority">
          {{
            item.priority === "must"
              ? "★"
              : item.priority === "should"
                ? "●"
                : "○"
          }}
        </span>
        <span class="checklist-text">{{ item.item }}</span>
        <span class="checklist-cat">{{ item.category_label }}</span>
      </div>
    </div>
    <div v-if="checklistReport" class="checklist-report">
      完成率: {{ checklistReport.rate }}% ({{ checklistReport.completed }}/{{
        checklistReport.total
      }})
      <span v-if="!checklistReport.must_completed" class="checklist-warning">
        ⚠️ 必选项未全部完成
      </span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  writingChecklist: {
    type: Array,
    required: true,
  },
  checklistReport: {
    type: Object,
    default: null,
  },
});

defineEmits(["generate-checklist", "check-checklist"]);
</script>

<style scoped>
.checklist-section {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.checklist-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
  color: #d4a017;
}

.checklist-actions {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}

.checklist-items {
  max-height: 300px;
  overflow-y: auto;
}

.checklist-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
  font-size: 12px;
  color: var(--text-primary, #ddd);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.checklist-item.item-done {
  opacity: 0.6;
  text-decoration: line-through;
}

.checklist-checkbox {
  font-size: 12px;
}

.checklist-priority {
  font-size: 10px;
}

.priority-must {
  color: #dc3545;
}
.priority-should {
  color: #ffc107;
}
.priority-nice {
  color: #28a745;
}

.checklist-text {
  flex: 1;
}

.checklist-cat {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  background: rgba(255, 255, 255, 0.05);
  padding: 1px 5px;
  border-radius: 3px;
}

.checklist-report {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  padding: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
}

.checklist-warning {
  color: #ffc107;
  margin-left: 8px;
}
</style>
