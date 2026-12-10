<template>
  <div
    v-if="issues.length === 0"
    class="readiness-empty"
    data-testid="readiness-no-issues"
  >
    没有阻断项或警告，可进入导出与人工抽样复核。
  </div>

  <div v-else class="issue-list" data-testid="readiness-issues">
    <div
      v-for="issue in issues"
      :key="issueKey(issue)"
      class="issue-row"
      :class="issue.severity"
    >
      <div class="issue-main">
        <div class="issue-title-line">
          <span class="issue-severity">{{ severityText(issue.severity) }}</span>
          <strong>{{ issue.code }}</strong>
          <button
            v-if="issue.chapter_number"
            class="chapter-pill"
            data-testid="readiness-chapter-link"
            :aria-label="`打开第${issue.chapter_number}章`"
            @click="$emit('open-chapter-number', issue.chapter_number)"
          >
            #{{ issue.chapter_number }}
          </button>
        </div>
        <p>{{ issue.message }}</p>
        <small>{{ issue.suggestion }}</small>
        <code v-if="issue.evidence">{{ issue.evidence }}</code>
      </div>
    </div>
  </div>
</template>

<script setup>
import { issueKey, severityText } from "../../utils/publishReadinessView";

defineProps({
  issues: { type: Array, required: true },
});

defineEmits(["open-chapter-number"]);
</script>

<style scoped>
.readiness-empty {
  padding: 22px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}

.issue-list {
  display: grid;
  gap: 10px;
}

.issue-row {
  padding: 12px 14px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}

.issue-row.blocker {
  border-left-color: #ef5350;
}

.issue-row.warning {
  border-left-color: #ffc107;
}

.issue-title-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.issue-title-line strong {
  color: var(--paper-white);
}

.issue-severity {
  padding: 2px 8px;
  border-radius: 12px;
  background: rgba(212, 168, 67, 0.16);
  color: var(--gold-light);
  font-size: 12px;
}

.issue-row.blocker .issue-severity {
  background: rgba(244, 67, 54, 0.2);
  color: #ff9b9b;
}

.issue-row.warning .issue-severity {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}

.issue-main p {
  margin: 0 0 5px 0;
  color: var(--paper-white);
  line-height: 1.5;
}

.issue-main small {
  display: block;
  color: var(--ink-light);
  line-height: 1.5;
}

.issue-main code {
  display: block;
  margin-top: 6px;
  padding: 6px 8px;
  color: var(--gold-light);
  background: rgba(0, 0, 0, 0.25);
  border-radius: 4px;
  white-space: pre-wrap;
}

.chapter-pill {
  padding: 3px 8px;
  border: 1px solid rgba(212, 168, 67, 0.45);
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.12);
  cursor: pointer;
  font-size: 12px;
}

.chapter-pill:hover {
  background: rgba(212, 168, 67, 0.22);
}
</style>
