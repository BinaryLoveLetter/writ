<template>
  <div class="self-check-head">
    <div>
      <h4>自检补齐计划</h4>
      <p>
        {{ summary.coverage_pct || 0 }}% 覆盖 ·
        {{ summary.missing_count || 0 }} 缺失 ·
        {{ summary.low_score_count || 0 }} 低分
      </p>
    </div>
    <span>{{ plan.content_included ? "包含正文" : "不含正文" }}</span>
  </div>
</template>

<script setup>
defineProps({
  plan: { type: Object, required: true },
  summary: { type: Object, required: true },
});
</script>

<style scoped>
.self-check-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.self-check-head h4 {
  margin: 0 0 4px 0;
  color: var(--gold-light);
  font-size: 14px;
}

.self-check-head p {
  margin: 0;
  color: var(--ink-light);
  font-size: 12px;
}

.self-check-head > span {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
