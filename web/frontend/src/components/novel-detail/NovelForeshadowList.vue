<template>
  <div class="foreshadow-list">
    <div
      v-for="foreshadow in foreshadows"
      :key="foreshadow.memory_key || foreshadow.id"
      class="foreshadow-item"
      :class="foreshadow.status"
    >
      <div class="fs-header">
        <span class="fs-status-badge" :class="foreshadow.status">
          {{ statusText(foreshadow.status) }}
        </span>
        <span v-if="foreshadow.importance" class="fs-importance">
          {{
            foreshadow.importance === "high"
              ? "🔴"
              : foreshadow.importance === "normal"
                ? "🟡"
                : "🟢"
          }}
        </span>
      </div>
      <div class="fs-desc">{{ foreshadow.description }}</div>
      <div class="fs-meta">
        <span>埋设：第{{ foreshadow.chapter_planted }}章</span>
        <span v-if="foreshadow.expected_payoff_chapter">
          预计回收：第{{ foreshadow.expected_payoff_chapter }}章
        </span>
        <span v-if="foreshadow.actual_payoff_chapter">
          实际回收：第{{ foreshadow.actual_payoff_chapter }}章
        </span>
      </div>
      <div v-if="foreshadow.status !== 'resolved'" class="fs-actions">
        <button
          class="btn-gothic btn-small"
          aria-label="标记回收"
          @click="$emit('resolve', foreshadow)"
        >
          ✅ 回收
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  foreshadows: { type: Array, default: () => [] },
  statusText: { type: Function, required: true },
});

defineEmits(["resolve"]);
</script>

<style scoped>
.foreshadow-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.foreshadow-item {
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  border-left: 3px solid var(--border-gold);
}

.foreshadow-item.planted {
  border-left-color: var(--gold-accent);
}

.foreshadow-item.resolved {
  border-left-color: #4caf50;
  opacity: 0.7;
}

.fs-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.fs-status-badge {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
  letter-spacing: 0.5px;
}

.fs-status-badge.planted {
  background: rgba(212, 168, 67, 0.2);
  color: var(--gold-light);
}

.fs-status-badge.resolved {
  background: rgba(76, 175, 80, 0.2);
  color: #81c784;
}

.fs-status-badge.abandoned {
  background: rgba(158, 158, 158, 0.2);
  color: #9e9e9e;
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

.fs-actions {
  margin-top: 8px;
}

.fs-importance {
  margin-left: auto;
}
</style>
