<template>
  <div v-if="suggestions.length" class="section">
    <h4 class="section-title">🔧 修复建议</h4>
    <div class="suggestion-list">
      <div
        v-for="(suggestion, index) in suggestions"
        :key="index"
        class="suggestion-row"
        :class="suggestion.severity"
      >
        <div class="suggestion-header">
          <span class="suggestion-severity">
            {{ severityLabel(suggestion.severity) }}
          </span>
          <strong>{{ suggestion.title }}</strong>
        </div>
        <p class="suggestion-detail">{{ suggestion.detail }}</p>
        <code class="suggestion-fix">{{ suggestion.fix }}</code>
      </div>
    </div>
  </div>
</template>

<script setup>
import { severityLabel } from "../../utils/vectorDiagnosticsView";

defineProps({
  suggestions: { type: Array, required: true },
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

.suggestion-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.suggestion-row {
  padding: 10px 12px;
  border-radius: 4px;
  border-left: 3px solid;
  background: rgba(0, 0, 0, 0.15);
}

.suggestion-row.critical {
  border-color: var(--cinnabar-light);
  background: rgba(201, 64, 50, 0.06);
}

.suggestion-row.error {
  border-color: #ff9800;
  background: rgba(255, 152, 0, 0.06);
}

.suggestion-row.warning {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.06);
}

.suggestion-row.info {
  border-color: #2196f3;
  background: rgba(33, 150, 243, 0.06);
}

.suggestion-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.suggestion-severity {
  font-size: 11px;
  white-space: nowrap;
}

.suggestion-header strong {
  font-size: 13px;
  color: var(--paper-white);
}

.suggestion-detail {
  margin: 4px 0;
  font-size: 12px;
  color: var(--ink-light);
}

.suggestion-fix {
  display: block;
  margin-top: 6px;
  padding: 6px 10px;
  font-size: 12px;
  background: rgba(0, 0, 0, 0.3);
  border-radius: 3px;
  color: var(--jade-light);
  word-break: break-all;
}
</style>
