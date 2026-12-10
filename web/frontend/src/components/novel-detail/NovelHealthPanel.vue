<template>
  <div v-if="healthData" class="health-panel gothic-card">
    <div class="section-header">
      <h3>🩺 小说健康度</h3>
      <button
        class="btn-gothic btn-small"
        aria-label="刷新健康度"
        @click="$emit('refresh')"
      >
        🔄 刷新
      </button>
    </div>
    <div class="health-overview">
      <NovelHealthScore :health-data="healthData" :health-level="healthLevel" />
      <NovelHealthDimensions :health-data="healthData" />
    </div>
  </div>
</template>

<script setup>
import NovelHealthDimensions from "./NovelHealthDimensions.vue";
import NovelHealthScore from "./NovelHealthScore.vue";

defineProps({
  healthData: { type: Object, default: null },
  healthLevel: { type: String, default: "" },
});

defineEmits(["refresh"]);
</script>

<style scoped>
.health-panel {
  margin-top: 16px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  color: var(--cinnabar);
  margin: 0;
}

.health-overview {
  display: flex;
  gap: 24px;
  align-items: flex-start;
}

@media (max-width: 768px) {
  .health-overview {
    flex-direction: column;
  }
}
</style>
