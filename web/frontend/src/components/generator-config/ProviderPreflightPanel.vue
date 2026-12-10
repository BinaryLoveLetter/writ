<template>
  <div class="provider-preflight">
    <div class="preflight-header">
      <div>
        <h4>生成前 API 预检</h4>
        <p>
          正式生成前可执行一次最小请求，提前发现鉴权、额度、模型或网络问题。
        </p>
      </div>
      <button
        class="btn-preflight"
        type="button"
        :disabled="running"
        @click="$emit('run')"
      >
        {{ running ? "预检中..." : "执行预检" }}
      </button>
    </div>

    <div v-if="result" class="preflight-result" :class="resultClass">
      <strong>{{ statusLabel }}</strong>
      <span>{{ result.operator_message || fallbackMessage }}</span>
      <small>
        模型：{{ result.model || "未识别" }}； 类型：{{
          result.client_type || "未知"
        }}； 延迟：{{ Number(result.latency_ms || 0) }}ms
      </small>
      <small v-if="result.category && result.category !== 'ok'">
        分类：{{ result.category }}；{{
          result.retryable ? "可重试" : "需处理配置或额度"
        }}
      </small>
    </div>
    <div v-else class="preflight-empty">
      当前未预检。真实长篇/千万字生产前建议先执行一次。
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  result: { type: Object, default: null },
  running: { type: Boolean, default: false },
});

defineEmits(["run"]);

const resultClass = computed(() => (props.result?.success ? "ok" : "failed"));
const statusLabel = computed(() =>
  props.result?.success ? "预检通过" : "预检失败",
);
const fallbackMessage = "Provider 预检已完成。";
</script>

<style scoped>
.provider-preflight {
  margin: 18px 0;
  padding: 14px;
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.preflight-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
}

.preflight-header h4 {
  margin: 0 0 6px;
  color: var(--gold-accent);
  font-size: 14px;
}

.preflight-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.btn-preflight {
  flex-shrink: 0;
  padding: 8px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  font-family: var(--font-primary);
}

.btn-preflight:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
}

.btn-preflight:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.preflight-result,
.preflight-empty {
  margin-top: 12px;
  padding: 10px 12px;
  border-radius: 4px;
  font-size: 13px;
  line-height: 1.6;
}

.preflight-result {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.preflight-result.ok {
  color: #8fe28f;
  background: rgba(76, 175, 80, 0.1);
  border: 1px solid rgba(76, 175, 80, 0.35);
}

.preflight-result.failed {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.35);
}

.preflight-result small,
.preflight-empty {
  color: var(--ink-light);
}

@media (max-width: 700px) {
  .preflight-header {
    align-items: stretch;
    flex-direction: column;
  }

  .btn-preflight {
    width: 100%;
  }
}
</style>
