<template>
  <div>
    <VectorReadinessStatus :diagnostics="diagnostics" />
    <VectorStatsGrid :diagnostics="diagnostics" />
  </div>
</template>

<script setup>
import VectorReadinessStatus from "./VectorReadinessStatus.vue";
import VectorStatsGrid from "./VectorStatsGrid.vue";

defineProps({
  diagnostics: { type: Object, required: true },
});
</script>
