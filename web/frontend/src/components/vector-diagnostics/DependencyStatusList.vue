<template>
  <div v-if="dependencies.length" class="section">
    <h4 class="section-title">📦 依赖状态</h4>
    <div class="dep-table">
      <div
        v-for="dep in dependencies"
        :key="dep.name"
        class="dep-row"
        :class="{ missing: !dep.available, required: dep.required }"
      >
        <span class="dep-name">{{ dep.name }}</span>
        <span class="dep-package">{{ dep.package }}</span>
        <span v-if="dep.version" class="dep-version">{{ dep.version }}</span>
        <span class="dep-status" :class="dep.available ? 'ok' : 'fail'">
          {{ dep.available ? "✅" : "❌" }}
        </span>
        <span v-if="dep.required" class="dep-tag required-tag">必需</span>
        <span v-else class="dep-tag optional-tag">可选</span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  dependencies: { type: Array, required: true },
});
</script>

<style scoped>
.section {
  margin-top: 20px;
}

.section-title {
  margin: 0 0 10px 0;
  font-size: 14px;
  color: var(--gold-accent);
}

.dep-table {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dep-row {
  display: grid;
  grid-template-columns: 1fr 1fr 80px 30px 50px;
  gap: 8px;
  align-items: center;
  padding: 6px 10px;
  font-size: 13px;
  border-radius: 3px;
  background: rgba(0, 0, 0, 0.15);
}

.dep-row.missing {
  background: rgba(201, 64, 50, 0.08);
}

.dep-name {
  color: var(--paper-white);
  font-weight: 500;
}

.dep-package {
  color: var(--ink-light);
  font-family: monospace;
  font-size: 12px;
}

.dep-version {
  color: var(--jade-light);
  font-family: monospace;
  font-size: 11px;
}

.dep-status.ok,
.dep-status.fail {
  text-align: center;
}

.dep-tag {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 10px;
  text-align: center;
}

.required-tag {
  background: rgba(201, 64, 50, 0.2);
  color: var(--cinnabar-light);
}

.optional-tag {
  background: rgba(121, 85, 72, 0.2);
  color: #bcaaa4;
}
</style>
