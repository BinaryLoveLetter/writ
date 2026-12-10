<template>
  <div
    v-if="summary"
    class="batch-export-summary gothic-card"
    data-testid="batch-export-summary"
  >
    <h4>导出联动</h4>
    <div class="readiness-stats">
      <div class="readiness-stat">
        <strong data-testid="export-ready-count">
          {{ summary.exportable_count }}
        </strong>
        <span>可导出</span>
      </div>
      <div class="readiness-stat blocker">
        <strong data-testid="export-blocked-count">
          {{ summary.blocked_count }}
        </strong>
        <span>阻断</span>
      </div>
      <div class="readiness-stat warning">
        <strong data-testid="export-warning-count">
          {{ summary.warning_count }}
        </strong>
        <span>警告</span>
      </div>
      <div class="readiness-stat failed">
        <strong data-testid="export-failed-count">
          {{ summary.failed_count }}
        </strong>
        <span>失败</span>
      </div>
    </div>
    <div class="export-items">
      <div
        v-for="item in summary.items"
        :key="'export-' + item.item_id"
        class="export-item"
        :class="{ ready: item.exportable }"
      >
        <span>{{ getNovelName(item.novel_id) }}</span>
        <small>{{ item.reason }}</small>
        <button
          v-if="item.export_target"
          class="btn-gothic btn-small"
          data-testid="export-open"
          @click="$emit('open-export', item.export_target)"
        >
          导出
        </button>
        <button
          v-else
          class="btn-gothic btn-small"
          data-testid="export-inspect"
          @click="$emit('open-novel', item.novel_id)"
        >
          查看
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  summary: { type: Object, default: null },
  availableNovels: { type: Array, required: true },
});

defineEmits(["open-export", "open-novel"]);

function getNovelName(novelId) {
  const novel = props.availableNovels.find((n) => n.id === novelId);
  return novel?.title || novelId;
}
</script>

<style scoped>
.batch-export-summary {
  padding: 0.85rem;
}

.batch-export-summary h4 {
  margin: 0 0 0.65rem;
}

.readiness-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(86px, 1fr));
  gap: 0.5rem;
}

.readiness-stat {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.55rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.readiness-stat strong {
  font-size: 1.1rem;
  color: var(--color-text, #ddd);
}

.readiness-stat span {
  color: var(--color-muted, #888);
  font-size: 0.75rem;
}

.readiness-stat.warning {
  border-color: rgba(208, 144, 80, 0.5);
}

.readiness-stat.warning strong {
  color: #d09050;
}

.readiness-stat.blocker,
.readiness-stat.failed {
  border-color: rgba(208, 80, 80, 0.5);
}

.readiness-stat.blocker strong,
.readiness-stat.failed strong {
  color: #d05050;
}

.export-items {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin-top: 0.75rem;
}

.export-item {
  display: grid;
  grid-template-columns: minmax(120px, 1fr) 2fr auto;
  gap: 0.5rem;
  align-items: center;
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.5rem;
}

.export-item.ready {
  border-color: rgba(80, 192, 80, 0.45);
}

.export-item span,
.export-item small {
  min-width: 0;
}

.export-item small {
  color: var(--color-muted, #888);
}
</style>
