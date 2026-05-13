<template>
  <section
    class="llm-control gothic-card"
    data-testid="llm-control-panel"
    aria-label="LLM 成本与质量控制"
  >
    <div class="llm-header">
      <div>
        <h3 class="cinnabar-text">LLM 成本与质量控制</h3>
        <p>模型路由、调用计数、剩余预算和风险提示</p>
      </div>
      <button
        class="btn-gothic btn-small"
        data-testid="llm-control-refresh"
        :disabled="loading"
        @click="loadReport"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && !report" class="llm-empty">
      正在加载 LLM 控制报告...
    </div>
    <div v-else-if="!report" class="llm-empty">暂无 LLM 控制报告。</div>

    <template v-else>
      <div class="llm-grid">
        <div class="llm-block">
          <span class="block-label">模型路由</span>
          <strong>{{ report.routing?.writing_model || "-" }}</strong>
          <small>监控：{{ report.routing?.monitoring_model || "-" }}</small>
          <small>{{
            report.routing?.is_dual_model ? "双模型分流" : "单模型路径"
          }}</small>
        </div>
        <div class="llm-block">
          <span class="block-label">调用计数</span>
          <strong>{{ report.usage?.total_calls || 0 }}</strong>
          <small
            >写作 {{ report.usage?.writing_calls || 0 }} / 监控
            {{ report.usage?.monitoring_calls || 0 }}</small
          >
        </div>
        <div class="llm-block">
          <span class="block-label">剩余规模</span>
          <strong>{{ report.budget?.remaining_chapters || 0 }} 章</strong>
          <small>{{
            formatWords(report.budget?.estimated_remaining_words || 0)
          }}</small>
        </div>
        <div class="llm-block">
          <span class="block-label">Token 预算</span>
          <strong>{{
            formatNumber(report.budget?.estimated_total_tokens || 0)
          }}</strong>
          <small>预估总 tokens</small>
        </div>
        <div class="llm-block">
          <span class="block-label">压测档位</span>
          <strong>{{
            report.drill?.recommended_profile ||
            report.budget?.recommended_drill_profile ||
            "-"
          }}</strong>
          <small
            >预计
            {{ formatNumber(report.budget?.estimated_total_calls || 0) }}
            次调用</small
          >
          <small
            >默认上限
            {{ report.drill?.guards?.max_chapters_without_allow_large || 30 }}
            章</small
          >
        </div>
      </div>

      <div class="llm-flags">
        <span :class="{ ok: report.routing?.api_key_configured }">
          {{
            report.routing?.api_key_configured
              ? "主模型 Key 已配置"
              : "主模型 Key 未配置"
          }}
        </span>
        <span :class="{ ok: report.routing?.base_url_configured }">
          {{
            report.routing?.base_url_configured
              ? "Base URL 已配置"
              : "Base URL 使用默认"
          }}
        </span>
        <span>{{ report.llm_calls ? "会调用 LLM" : "本报告不调用 LLM" }}</span>
      </div>

      <div
        v-if="report.warnings?.length"
        class="llm-warnings"
        data-testid="llm-control-warnings"
      >
        <div v-for="warning in report.warnings" :key="warning">
          {{ warning }}
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const loading = ref(false);
const report = ref(null);

function formatNumber(value) {
  return Number(value || 0).toLocaleString();
}

function formatWords(value) {
  const words = Number(value || 0);
  if (words >= 10000) return `${(words / 10000).toFixed(1)} 万字`;
  return `${words.toLocaleString()} 字`;
}

async function loadReport() {
  if (!props.novelId) return;
  loading.value = true;
  try {
    const res = await axios.get(`/novels/${props.novelId}/llm-control-report`);
    report.value = res.data.data || res.data;
  } catch (error) {
    showToast("LLM 控制报告加载失败", "warning");
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.novelId,
  () => {
    report.value = null;
    loadReport();
  },
);

onMounted(() => {
  loadReport();
});
</script>

<style scoped>
.llm-control {
  margin: 20px 0;
  padding: 22px;
}
.llm-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.llm-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}
.llm-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}
.llm-empty {
  padding: 22px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
.llm-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
}
.llm-block {
  display: grid;
  gap: 6px;
  padding: 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}
.block-label {
  color: var(--ink-light);
  font-size: 12px;
}
.llm-block strong {
  color: var(--gold-light);
  font-size: 18px;
  word-break: break-word;
}
.llm-block small {
  color: var(--ink-light);
  line-height: 1.4;
}
.llm-flags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}
.llm-flags span {
  padding: 4px 9px;
  border: 1px solid rgba(255, 193, 7, 0.35);
  border-radius: 12px;
  color: #ffc107;
  background: rgba(255, 193, 7, 0.08);
  font-size: 12px;
}
.llm-flags span.ok {
  border-color: rgba(76, 175, 80, 0.35);
  color: #8fe28f;
  background: rgba(76, 175, 80, 0.08);
}
.llm-warnings {
  display: grid;
  gap: 6px;
  margin-top: 12px;
  color: #ffc107;
  font-size: 13px;
}
.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}
.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 900px) {
  .llm-header,
  .llm-grid {
    grid-template-columns: 1fr;
  }
  .llm-header {
    align-items: flex-start;
  }
}
</style>
