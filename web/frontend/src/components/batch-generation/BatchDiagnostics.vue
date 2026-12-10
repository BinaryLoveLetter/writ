<template>
  <div
    v-if="diagnostics"
    class="batch-diagnostics gothic-card"
    data-testid="batch-diagnostics"
  >
    <h4>失败诊断</h4>
    <div class="diagnostic-stats">
      <div class="diagnostic-stat failed">
        <strong data-testid="diagnostic-failed">
          {{ diagnostics.summary.failed_items }}
        </strong>
        <span>失败作品</span>
      </div>
      <div class="diagnostic-stat warning">
        <strong data-testid="diagnostic-issues">
          {{ diagnostics.summary.completed_with_issues }}
        </strong>
        <span>部分完成</span>
      </div>
      <div class="diagnostic-stat">
        <strong data-testid="diagnostic-resumable">
          {{ diagnostics.summary.resumable_items }}
        </strong>
        <span>可恢复</span>
      </div>
      <div class="diagnostic-stat blocker">
        <strong data-testid="diagnostic-blocked">
          {{ diagnostics.summary.blocked_exports }}
        </strong>
        <span>发布阻断</span>
      </div>
    </div>
    <div class="diagnostic-items">
      <div
        v-for="item in actionableItems"
        :key="item.item_id"
        class="diagnostic-item"
        :class="item.error_category"
      >
        <div class="diagnostic-item-header">
          <strong>{{ getNovelName(item.novel_id) }}</strong>
          <span>{{ diagnosisLabel(item.error_category) }}</span>
        </div>
        <div class="diagnostic-meta">
          <span v-if="item.failed_chapters?.length">
            失败章节: {{ item.failed_chapters.join(", ") }}
          </span>
          <span v-if="item.is_resumable">
            断点 {{ item.checkpoint_completed_chapters }}/{{
              item.checkpoint_total_chapters
            }}
          </span>
          <span
            v-if="
              item.publish_readiness_score !== null &&
              item.publish_readiness_score !== undefined
            "
          >
            就绪 {{ item.publish_readiness_score }}%
          </span>
          <span v-if="item.export_status">{{ item.export_status }}</span>
        </div>
        <div v-if="item.error_summary" class="diagnostic-error">
          {{ item.error_summary }}
        </div>
        <div v-if="item.recommended_actions?.length" class="diagnostic-actions">
          <button
            v-for="action in item.recommended_actions"
            :key="item.item_id + '-' + action.code"
            class="btn-gothic btn-small"
            :data-testid="'diagnostic-action-' + action.code"
            @click="$emit('action', action)"
          >
            {{ action.label }}
          </button>
        </div>
      </div>
      <div v-if="actionableItems.length === 0" class="diagnostic-empty">
        暂无需要处理的失败项。
      </div>
    </div>
  </div>
</template>

<script setup>
import { diagnosisLabel } from "../../utils/batchGenerationView";

const props = defineProps({
  diagnostics: { type: Object, default: null },
  actionableItems: { type: Array, required: true },
  availableNovels: { type: Array, required: true },
});

defineEmits(["action"]);

function getNovelName(novelId) {
  const novel = props.availableNovels.find((n) => n.id === novelId);
  return novel?.title || novelId;
}
</script>

<style scoped>
.batch-diagnostics {
  padding: 0.85rem;
}

.batch-diagnostics h4 {
  margin: 0 0 0.65rem;
}

.diagnostic-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(86px, 1fr));
  gap: 0.5rem;
}

.diagnostic-stat {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.55rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.diagnostic-stat strong {
  font-size: 1.1rem;
  color: var(--color-text, #ddd);
}

.diagnostic-stat span {
  color: var(--color-muted, #888);
  font-size: 0.75rem;
}

.diagnostic-stat.failed,
.diagnostic-stat.blocker {
  border-color: rgba(208, 80, 80, 0.5);
}

.diagnostic-stat.failed strong,
.diagnostic-stat.blocker strong {
  color: #d05050;
}

.diagnostic-stat.warning {
  border-color: rgba(208, 144, 80, 0.5);
}

.diagnostic-stat.warning strong {
  color: #d09050;
}

.diagnostic-items {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-top: 0.75rem;
}

.diagnostic-item {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.6rem;
}

.diagnostic-item.failed_chapters,
.diagnostic-item.task_failed,
.diagnostic-item.publish_blocked {
  border-color: rgba(208, 80, 80, 0.5);
}

.diagnostic-item.completed_with_issues,
.diagnostic-item.stale_task {
  border-color: rgba(208, 144, 80, 0.5);
}

.diagnostic-item-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.diagnostic-item-header span {
  color: #d09050;
  font-size: 0.8rem;
}

.diagnostic-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 0.4rem;
  color: var(--color-muted, #888);
  font-size: 0.8rem;
}

.diagnostic-error {
  margin-top: 0.4rem;
  color: #d05050;
  font-size: 0.82rem;
  line-height: 1.45;
}

.diagnostic-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-top: 0.55rem;
}

.diagnostic-empty {
  color: var(--color-muted, #888);
  font-size: 0.85rem;
}
</style>
