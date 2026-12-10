<template>
  <div v-if="items.length > 0" class="batch-items">
    <div
      v-for="item in items"
      :key="item.item_id"
      class="batch-item-card"
      :class="item.status"
    >
      <div class="item-header">
        <strong>{{ getNovelName(item.novel_id) }}</strong>
        <span class="item-status" :class="item.status">
          {{ itemStatusLabels[item.status] || item.status }}
        </span>
      </div>
      <div class="item-meta">
        <span>
          {{ item.completed_chapter_count || 0 }}/{{
            item.config?.total_chapters || "-"
          }}
          章
        </span>
        <span v-if="item.failed_chapter_count">
          失败 {{ item.failed_chapter_count }}
        </span>
        <span
          v-if="
            item.publish_readiness_score !== undefined &&
            item.publish_readiness_score !== null
          "
        >
          就绪 {{ item.publish_readiness_score }}%
        </span>
        <span v-if="item.export_status">{{ item.export_status }}</span>
        <span v-if="item.config?.runtime_integrity_check_interval">
          熔断间隔 每{{ item.config.runtime_integrity_check_interval }}章
        </span>
      </div>
      <div v-if="item.error_summary" class="item-error">
        {{ item.error_summary }}
      </div>
    </div>
  </div>
  <div v-else class="batch-empty">批次中暂无作品。</div>
</template>

<script setup>
const props = defineProps({
  items: { type: Array, required: true },
  availableNovels: { type: Array, required: true },
  itemStatusLabels: { type: Object, required: true },
});

function getNovelName(novelId) {
  const novel = props.availableNovels.find((n) => n.id === novelId);
  return novel?.title || novelId;
}
</script>

<style scoped>
.batch-items {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.batch-item-card {
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.6rem 0.75rem;
}

.batch-item-card.running {
  border-color: #5ba0d0;
}

.batch-item-card.failed {
  border-color: #d05050;
  background: rgba(208, 80, 80, 0.05);
}

.batch-item-card.completed {
  border-color: #50c050;
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.35rem;
}

.item-status {
  font-size: 0.75rem;
  padding: 0.1rem 0.4rem;
  border-radius: 3px;
  background: #333;
}

.item-status.running {
  background: #1a3a5c;
  color: #5ba0d0;
}

.item-status.failed {
  background: #3a1a1a;
  color: #d05050;
}

.item-status.completed {
  background: #1a3a1a;
  color: #50c050;
}

.item-meta {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  font-size: 0.8rem;
  color: var(--color-muted, #888);
}

.item-error {
  margin-top: 0.4rem;
  color: #d05050;
  font-size: 0.8rem;
}

.batch-empty {
  text-align: center;
  padding: 1.5rem;
  color: var(--color-muted, #888);
  font-size: 0.9rem;
}
</style>
