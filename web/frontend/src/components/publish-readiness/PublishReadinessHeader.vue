<template>
  <div class="readiness-header">
    <div>
      <h3 class="cinnabar-text">发布就绪检查</h3>
      <p>离线门槛、阻断项和发布前修复建议</p>
    </div>
    <div class="readiness-actions">
      <button
        class="btn-gothic btn-small"
        data-testid="readiness-threshold-toggle"
        aria-label="查看发布门槛"
        @click="$emit('toggle-thresholds')"
      >
        {{ showThresholds ? "收起门槛" : "查看门槛" }}
      </button>
      <button
        class="btn-gothic btn-small"
        data-testid="readiness-calibration-toggle"
        aria-label="记录校准"
        @click="$emit('toggle-calibration')"
      >
        {{ showCalibration ? "收起校准" : "记录校准" }}
      </button>
      <button
        class="btn-gothic btn-small"
        :disabled="loading"
        aria-label="刷新发布就绪检查"
        @click="$emit('refresh')"
      >
        {{ loading ? "检查中..." : "刷新" }}
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
  showCalibration: {
    type: Boolean,
    default: false,
  },
  showThresholds: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["refresh", "toggle-calibration", "toggle-thresholds"]);
</script>

<style scoped>
.readiness-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}

.readiness-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}

.readiness-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.readiness-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .readiness-header {
    grid-template-columns: 1fr;
    align-items: flex-start;
  }

  .readiness-actions {
    justify-content: flex-start;
  }
}
</style>
