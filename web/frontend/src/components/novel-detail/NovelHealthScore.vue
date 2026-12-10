<template>
  <div class="health-score" :class="healthLevel">
    <span class="score-number">{{ healthData.overall_health ?? 0 }}</span>
    <span class="score-label">/ 100</span>
  </div>
</template>

<script setup>
defineProps({
  healthData: { type: Object, required: true },
  healthLevel: { type: String, default: "" },
});
</script>

<style scoped>
.health-score {
  display: flex;
  align-items: baseline;
  gap: 4px;
  padding: 16px 24px;
  border-radius: 8px;
  font-weight: 700;
  min-width: 100px;
  justify-content: center;
}

.health-score.good {
  background: rgba(76, 175, 80, 0.15);
  color: #81c784;
}

.health-score.warning {
  background: rgba(255, 193, 7, 0.15);
  color: #ffc107;
}

.health-score.danger {
  background: rgba(244, 67, 54, 0.15);
  color: #ef5350;
}

.score-number {
  font-size: 36px;
}

.score-label {
  font-size: 14px;
  opacity: 0.7;
}

@media (max-width: 768px) {
  .health-score {
    align-self: center;
  }
}
</style>
