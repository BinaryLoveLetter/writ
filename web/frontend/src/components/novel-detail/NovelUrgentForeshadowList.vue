<template>
  <div v-if="urgentForeshadows.length > 0" class="urgent-foreshadows">
    <h4 class="urgent-title">⚠️ 需要回收的伏笔</h4>
    <div
      v-for="foreshadow in urgentForeshadows"
      :key="foreshadow.memory_key"
      class="foreshadow-item urgent"
    >
      <div class="fs-desc">{{ foreshadow.description }}</div>
      <div class="fs-meta">
        <span class="fs-badge" :class="foreshadow.urgency">
          {{ foreshadow.urgency === "overdue" ? "已逾期" : "即将到期" }}
        </span>
        <span>埋设于第{{ foreshadow.chapter_planted }}章</span>
      </div>
      <button
        class="btn-gothic btn-small"
        aria-label="标记回收"
        @click="$emit('resolve', foreshadow)"
      >
        ✅ 标记回收
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  urgentForeshadows: { type: Array, default: () => [] },
});

defineEmits(["resolve"]);
</script>

<style scoped>
.urgent-foreshadows {
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.3);
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 16px;
}

.urgent-title {
  color: #ffc107;
  margin: 0 0 10px 0;
  font-size: 14px;
}

.foreshadow-item {
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  border-left: 3px solid var(--border-gold);
}

.foreshadow-item.urgent {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.05);
}

.fs-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
}

.fs-badge.overdue {
  background: rgba(244, 67, 54, 0.2);
  color: #ef5350;
}

.fs-badge.warning {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}

.fs-desc {
  color: var(--paper-white);
  font-size: 14px;
  margin-bottom: 6px;
  line-height: 1.5;
}

.fs-meta {
  display: flex;
  gap: 14px;
  color: var(--ink-light);
  font-size: 12px;
  flex-wrap: wrap;
}
</style>
