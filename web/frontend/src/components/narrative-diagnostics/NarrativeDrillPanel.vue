<template>
  <div class="drill-panel" data-testid="narrative-drill-panel">
    <div class="drill-head">
      <div>
        <strong>章节范围审计</strong>
        <p>
          显式运行 metadata-only drill；最多 20 章，会持久化 audit，不调用 LLM。
        </p>
      </div>
      <button
        class="btn-gothic btn-small"
        :disabled="running || !canRun"
        data-testid="narrative-run-drill"
        @click="$emit('run')"
      >
        {{ running ? "运行中..." : "运行 drill" }}
      </button>
    </div>
    <div class="drill-inputs">
      <label>
        起始章
        <input
          :value="startChapter"
          data-testid="narrative-drill-start"
          type="number"
          min="1"
          @input="$emit('update:startChapter', Number($event.target.value))"
        />
      </label>
      <label>
        结束章
        <input
          :value="endChapter"
          data-testid="narrative-drill-end"
          type="number"
          min="1"
          @input="$emit('update:endChapter', Number($event.target.value))"
        />
      </label>
      <label>
        证据上限
        <input
          :value="evidenceLimit"
          data-testid="narrative-drill-evidence-limit"
          type="number"
          min="1"
          max="20"
          @input="$emit('update:evidenceLimit', Number($event.target.value))"
        />
      </label>
    </div>
    <p
      v-if="validationMessage"
      class="drill-warning"
      data-testid="narrative-drill-validation"
    >
      {{ validationMessage }}
    </p>
    <p
      v-if="errorMessage"
      class="drill-error"
      data-testid="narrative-drill-error"
    >
      {{ errorMessage }}
    </p>
    <div
      v-if="result"
      class="drill-result"
      data-testid="narrative-drill-result"
    >
      <span>章节 {{ result.start_chapter }}-{{ result.end_chapter }}</span>
      <span>{{ result.chapter_count || 0 }} 章</span>
      <span>audit {{ result.summary?.audit_ids?.length || 0 }}</span>
      <span>覆盖率 {{ percent(result.summary?.avg_evidence_coverage) }}</span>
      <span>LLM {{ yesNo(result.llm_calls) }}</span>
    </div>
  </div>
</template>

<script setup>
import { percent, yesNo } from "../../utils/narrativeDiagnosticsView";

defineProps({
  running: { type: Boolean, default: false },
  canRun: { type: Boolean, default: false },
  startChapter: { type: Number, required: true },
  endChapter: { type: Number, required: true },
  evidenceLimit: { type: Number, required: true },
  validationMessage: { type: String, default: "" },
  errorMessage: { type: String, default: "" },
  result: { type: Object, default: null },
});

defineEmits([
  "run",
  "update:startChapter",
  "update:endChapter",
  "update:evidenceLimit",
]);
</script>

<style scoped>
.drill-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border: 1px solid rgba(212, 168, 67, 0.18);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.drill-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.drill-head p {
  margin: 4px 0 0;
  color: var(--ink-light);
  font-size: 12px;
}

.drill-inputs {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.drill-inputs label {
  display: grid;
  gap: 4px;
  color: var(--ink-light);
  font-size: 12px;
}

.drill-inputs input {
  width: 100%;
  padding: 7px 8px;
  color: var(--ink-primary);
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid rgba(212, 168, 67, 0.25);
  border-radius: 4px;
}

.drill-warning,
.drill-error {
  margin: 0;
  font-size: 12px;
}

.drill-warning {
  color: var(--gold-accent);
}

.drill-error {
  color: var(--cinnabar-light);
}

.drill-result {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.drill-result span {
  padding: 4px 8px;
  border-radius: 4px;
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.1);
  font-size: 12px;
}

@media (max-width: 760px) {
  .drill-head {
    flex-direction: column;
  }

  .drill-inputs {
    grid-template-columns: 1fr;
  }
}
</style>
