<template>
  <div>
    <div class="readiness-banner" :class="readinessClassValue">
      <span class="readiness-icon">{{ readinessIconValue }}</span>
      <div class="readiness-body">
        <span class="readiness-text">{{ readinessLabelValue }}</span>
        <span
          v-if="diagnostics.degraded_to_keyword"
          class="keyword-fallback-badge"
        >
          当前使用关键词搜索
        </span>
      </div>
    </div>

    <div class="status-indicators">
      <div class="indicator-row">
        <span class="indicator-label">语义检索状态</span>
        <span class="indicator-value" :class="readinessClassValue">
          {{ readinessStatusTextValue }}
        </span>
      </div>
      <div class="indicator-row">
        <span class="indicator-label">关键词降级 (fallback)</span>
        <span
          v-if="diagnostics.degraded_to_keyword"
          class="indicator-value fallback-on"
        >
          是
        </span>
        <span v-else class="indicator-value fallback-off">否</span>
      </div>
      <div class="indicator-row">
        <span class="indicator-label">运行时模型检查</span>
        <span
          v-if="runtimeCheckedValue"
          class="indicator-value"
          :class="modelPassedValue ? 'check-pass' : 'check-fail'"
        >
          {{ modelPassedValue ? "已通过" : "未通过" }}
        </span>
        <span v-else class="indicator-value check-pending">未执行</span>
      </div>
    </div>

    <div
      v-if="diagnostics.degraded_to_keyword && diagnostics.degrade_reason"
      class="degrade-reason"
    >
      <span class="degrade-reason-label">降级原因：</span>
      <span class="degrade-reason-text">{{ diagnostics.degrade_reason }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import {
  modelPassed,
  readinessClass,
  readinessIcon,
  readinessLabel,
  readinessStatusText,
  runtimeChecked,
} from "../../utils/vectorDiagnosticsView";

const props = defineProps({
  diagnostics: { type: Object, required: true },
});

const readinessClassValue = computed(() =>
  readinessClass(props.diagnostics.readiness),
);
const readinessIconValue = computed(() =>
  readinessIcon(props.diagnostics.readiness),
);
const readinessLabelValue = computed(() =>
  readinessLabel(props.diagnostics.readiness),
);
const readinessStatusTextValue = computed(() =>
  readinessStatusText(props.diagnostics.readiness),
);
const runtimeCheckedValue = computed(() =>
  runtimeChecked(props.diagnostics.runtime),
);
const modelPassedValue = computed(() => modelPassed(props.diagnostics.runtime));
</script>

<style scoped>
.readiness-banner {
  padding: 10px 16px;
  border-radius: 6px;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.readiness-body {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  flex: 1;
}

.keyword-fallback-badge {
  display: inline-block;
  padding: 2px 8px;
  font-size: 11px;
  border-radius: 10px;
  background: rgba(212, 168, 67, 0.25);
  color: var(--gold-accent);
  white-space: nowrap;
}

.readiness-banner.ready {
  background: rgba(71, 161, 111, 0.12);
  border: 1px solid var(--jade-light);
  color: var(--jade-light);
}

.readiness-banner.degraded {
  background: rgba(212, 168, 67, 0.12);
  border: 1px solid var(--gold-accent);
  color: var(--gold-accent);
}

.readiness-banner.degraded .keyword-fallback-badge {
  background: rgba(212, 168, 67, 0.35);
}

.readiness-banner.not-built {
  background: rgba(121, 85, 72, 0.12);
  border: 1px solid #795548;
  color: #bcaaa4;
}

.readiness-banner.unavailable {
  background: rgba(201, 64, 50, 0.12);
  border: 1px solid var(--cinnabar-light);
  color: var(--cinnabar-light);
}

.readiness-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.status-indicators {
  margin-bottom: 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.indicator-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  padding: 4px 8px;
  border-radius: 3px;
  background: rgba(0, 0, 0, 0.12);
}

.indicator-label {
  color: var(--ink-light);
  min-width: 150px;
}

.indicator-value {
  font-weight: 600;
}

.indicator-value.ready {
  color: var(--jade-light);
}

.indicator-value.degraded {
  color: var(--gold-accent);
}

.indicator-value.not-built {
  color: #bcaaa4;
}

.indicator-value.unavailable {
  color: var(--cinnabar-light);
}

.indicator-value.fallback-on {
  color: var(--gold-accent);
}

.indicator-value.fallback-off,
.indicator-value.check-pass {
  color: var(--jade-light);
}

.indicator-value.check-fail {
  color: var(--cinnabar-light);
}

.indicator-value.check-pending {
  color: var(--ink-medium);
}

.degrade-reason {
  padding: 8px 12px;
  margin-bottom: 14px;
  font-size: 12px;
  background: rgba(212, 168, 67, 0.06);
  border: 1px solid rgba(212, 168, 67, 0.2);
  border-radius: 4px;
  color: var(--ink-light);
}

.degrade-reason-label {
  color: var(--gold-accent);
  font-weight: 600;
}

.degrade-reason-text {
  word-break: break-word;
}
</style>
