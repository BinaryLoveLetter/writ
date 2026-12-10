<template>
  <div class="calibration-block" data-testid="readiness-calibration-form">
    <div class="threshold-head">
      <h4>样本校准记录</h4>
      <span>不保存正文或密钥</span>
    </div>
    <div class="calibration-grid">
      <label>
        <span>人工结论</span>
        <select
          :value="manualVerdict"
          data-testid="calibration-verdict"
          @change="$emit('update:manualVerdict', $event.target.value)"
        >
          <option value="pass">可发布</option>
          <option value="needs_edit">需修改</option>
          <option value="reject">不可发布</option>
        </select>
      </label>
      <label>
        <span>复核人</span>
        <input
          :value="reviewer"
          data-testid="calibration-reviewer"
          placeholder="可留空"
          @input="$emit('update:reviewer', $event.target.value)"
        />
      </label>
      <label class="wide">
        <span>问题标签</span>
        <input
          :value="tagsText"
          data-testid="calibration-tags"
          placeholder="例如：节奏慢, 人设弱, 结尾钩子不足"
          @input="$emit('update:tagsText', $event.target.value)"
        />
      </label>
      <label class="wide">
        <span>备注</span>
        <textarea
          :value="notes"
          data-testid="calibration-notes"
          rows="3"
          placeholder="只记录校准结论，不粘贴正文片段"
          @input="$emit('update:notes', $event.target.value)"
        ></textarea>
      </label>
    </div>
    <div class="calibration-actions">
      <button
        class="btn-gothic btn-primary btn-small"
        data-testid="calibration-submit"
        :disabled="saving || !canSave"
        @click="$emit('save')"
      >
        {{ saving ? "保存中..." : "保存校准" }}
      </button>
      <span
        v-if="saved"
        class="calibration-saved"
        data-testid="calibration-saved"
      >
        已保存校准记录
      </span>
    </div>

    <div
      v-if="report"
      class="calibration-report"
      data-testid="calibration-report"
    >
      <div class="threshold-head">
        <h4>校准摘要</h4>
        <span>{{ report.total_records || 0 }} 条记录</span>
      </div>
      <div class="calibration-metrics">
        <span>人工可发布 {{ report.verdict_counts?.pass || 0 }}</span>
        <span>需修改 {{ report.verdict_counts?.needs_edit || 0 }}</span>
        <span>不可发布 {{ report.verdict_counts?.reject || 0 }}</span>
        <span>平均差异 {{ formatNumber(report.score_delta_avg || 0) }}</span>
      </div>
      <div v-if="report.threshold_advice?.length" class="calibration-advice">
        <div
          v-for="item in report.threshold_advice"
          :key="item.message"
          :class="item.level"
        >
          {{ item.message }}
        </div>
      </div>
      <div v-if="report.records?.length" class="calibration-records">
        <div
          v-for="record in report.records.slice(0, 3)"
          :key="record.id"
          class="calibration-record"
        >
          <strong>{{ verdictText(record.manual_verdict) }}</strong>
          <span>{{ formatNumber(record.readiness_score) }} 分</span>
          <small>{{ record.issue_tags?.join("、") || "无标签" }}</small>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { formatNumber, verdictText } from "../../utils/publishReadinessView";

defineProps({
  manualVerdict: { type: String, required: true },
  reviewer: { type: String, default: "" },
  tagsText: { type: String, default: "" },
  notes: { type: String, default: "" },
  saving: { type: Boolean, default: false },
  saved: { type: Boolean, default: false },
  canSave: { type: Boolean, default: false },
  report: { type: Object, default: null },
});

defineEmits([
  "save",
  "update:manualVerdict",
  "update:reviewer",
  "update:tagsText",
  "update:notes",
]);
</script>

<style scoped>
.calibration-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.threshold-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.threshold-head h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 15px;
}

.threshold-head span {
  color: var(--ink-light);
  font-size: 12px;
}

.calibration-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.calibration-grid label {
  display: grid;
  gap: 6px;
  color: var(--ink-light);
  font-size: 12px;
}

.calibration-grid label.wide {
  grid-column: 1 / -1;
}

.calibration-grid input,
.calibration-grid select,
.calibration-grid textarea {
  width: 100%;
  padding: 9px 10px;
  color: var(--paper-white);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.24);
}

.calibration-grid textarea {
  resize: vertical;
  min-height: 78px;
}

.calibration-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
}

.calibration-saved {
  color: #8fe28f;
  font-size: 13px;
}

.calibration-report {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--border-ink);
}

.calibration-metrics,
.calibration-records {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.calibration-metrics span,
.calibration-record {
  padding: 6px 9px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--ink-light);
  background: rgba(0, 0, 0, 0.14);
  font-size: 12px;
}

.calibration-advice {
  display: grid;
  gap: 6px;
  margin: 10px 0;
  color: var(--gold-light);
  font-size: 13px;
  line-height: 1.5;
}

.calibration-advice .warning {
  color: #ffc107;
}

.calibration-advice .pass {
  color: #8fe28f;
}

.calibration-record {
  display: grid;
  gap: 3px;
  min-width: 150px;
}

.calibration-record strong {
  color: var(--paper-white);
}

.calibration-record small {
  color: var(--ink-light);
}

@media (max-width: 760px) {
  .calibration-grid {
    grid-template-columns: 1fr;
  }
}
</style>
