<template>
  <div class="ai-foreshadow">
    <div v-if="loading" class="ref-loading">⏳ 加载伏笔数据...</div>
    <div v-else-if="foreshadows.length > 0" class="foreshadow-content">
      <div class="foreshadow-stats">
        <span class="fs-stat">🌱 已种: {{ plantedCount }}</span>
        <span class="fs-stat">✅ 已收: {{ resolvedCount }}</span>
        <span class="fs-stat">⚠️ 紧急: {{ urgentCount }}</span>
      </div>
      <div
        v-for="foreshadow in foreshadows"
        :key="foreshadow.key || foreshadow.id"
        class="foreshadow-card"
        :class="'status-' + foreshadow.status"
      >
        <div class="fs-header">
          <span class="fs-name">
            {{
              foreshadow.description?.slice(0, 30) || foreshadow.key || "未命名"
            }}
          </span>
          <span class="fs-status-badge" :class="'badge-' + foreshadow.status">
            {{ foreshadow.status }}
          </span>
        </div>
        <div class="fs-meta">
          <span v-if="foreshadow.planted_chapter">
            🌱 第{{ foreshadow.planted_chapter }}章
          </span>
          <span v-if="foreshadow.target_chapter">
            🎯 第{{ foreshadow.target_chapter }}章
          </span>
          <span
            v-if="foreshadow.urgency"
            class="fs-urgency"
            :class="'urgency-' + foreshadow.urgency"
          >
            {{ foreshadow.urgency }}
          </span>
        </div>
        <div v-if="foreshadow.description" class="fs-desc">
          {{ foreshadow.description }}
        </div>
      </div>
    </div>
    <div v-else class="ref-empty">暂无伏笔数据</div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  loading: { type: Boolean, default: false },
  foreshadows: { type: Array, required: true },
});

const plantedCount = computed(
  () =>
    props.foreshadows.filter(
      (foreshadow) =>
        foreshadow.status === "planted" || foreshadow.status === "active",
    ).length,
);

const resolvedCount = computed(
  () =>
    props.foreshadows.filter((foreshadow) => foreshadow.status === "resolved")
      .length,
);

const urgentCount = computed(
  () =>
    props.foreshadows.filter((foreshadow) => foreshadow.urgency === "high")
      .length,
);
</script>

<style scoped>
.ai-foreshadow {
  max-height: 400px;
  overflow-y: auto;
}

.foreshadow-stats {
  display: flex;
  gap: 12px;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-bottom: 10px;
  justify-content: space-around;
}

.fs-stat {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
}

.foreshadow-card {
  padding: 8px 10px;
  margin-bottom: 6px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  border-left: 3px solid var(--border-color, #333);
}

.foreshadow-card.status-planted,
.foreshadow-card.status-active {
  border-left-color: #28a745;
}

.foreshadow-card.status-resolved {
  border-left-color: #6c757d;
  opacity: 0.7;
}

.foreshadow-card.status-overdue {
  border-left-color: #dc3545;
}

.fs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.fs-name {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  font-weight: 500;
}

.fs-status-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  font-weight: bold;
  text-transform: uppercase;
}

.badge-planted,
.badge-active {
  background: rgba(40, 167, 69, 0.2);
  color: #28a745;
}

.badge-resolved {
  background: rgba(108, 117, 125, 0.2);
  color: #6c757d;
}

.badge-overdue {
  background: rgba(220, 53, 69, 0.2);
  color: #dc3545;
}

.fs-meta {
  display: flex;
  gap: 10px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.fs-urgency {
  font-weight: bold;
}

.urgency-high {
  color: #dc3545;
}

.urgency-medium {
  color: #ffc107;
}

.urgency-low {
  color: #28a745;
}

.fs-desc {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  line-height: 1.4;
}

.ref-loading,
.ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}
</style>
