<template>
  <div v-if="visible" class="intervention-summary">
    <div>
      <strong>{{ summary.total || 0 }}</strong>
      <span>章节</span>
    </div>
    <div>
      <strong>{{ summary.blocker || 0 }}</strong>
      <span>阻断</span>
    </div>
    <div>
      <strong>{{ summary.warning || 0 }}</strong>
      <span>待优化</span>
    </div>
    <div>
      <strong>{{ summary.ready || 0 }}</strong>
      <span>可复核</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  visible: { type: Boolean, default: false },
  summary: { type: Object, required: true },
});
</script>

<style scoped>
.intervention-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(90px, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}

.intervention-summary > div {
  padding: 10px;
  text-align: center;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.intervention-summary strong {
  display: block;
  color: var(--gold-light);
  font-size: 22px;
}

.intervention-summary span {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
