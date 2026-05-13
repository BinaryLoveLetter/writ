<template>
  <section class="vector-diagnostics gothic-card" aria-label="语义检索诊断">
    <div class="diagnostics-header">
      <div>
        <h3 class="cinnabar-text">🔮 语义检索诊断</h3>
        <p>向量索引状态、依赖检查、降级原因和修复建议</p>
      </div>
      <div class="diagnostics-actions">
        <button
          class="btn-gothic btn-small"
          :disabled="loading"
          aria-label="刷新诊断"
          @click="loadDiagnostics"
        >
          {{ loading ? "加载中..." : "🔄 刷新" }}
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="checkingModel"
          style="border-color: #9c27b0"
          aria-label="运行时诊断"
          @click="runModelCheck"
        >
          {{ checkingModel ? "⏳ 模型检测中..." : "🧠 运行诊断" }}
        </button>
        <button
          class="btn-gothic btn-small"
          style="border-color: #e91e63"
          aria-label="构建向量索引"
          @click="$emit('build-index')"
        >
          🔮 构建索引
        </button>
      </div>
    </div>

    <div v-if="loading && !diagnostics" class="diagnostics-empty">
      正在加载诊断数据...
    </div>
    <div
      v-else-if="checkingModel && diagnostics"
      class="diagnostics-empty"
      style="color: #9c27b0"
    >
      ⏳ 正在运行模型诊断，可能需要数十秒...
    </div>
    <div v-else-if="errorMessage" class="diagnostics-error">
      {{ errorMessage }}
    </div>

    <template v-if="diagnostics">
      <div class="readiness-banner" :class="readinessClass">
        <span class="readiness-icon">{{ readinessIcon }}</span>
        <div class="readiness-body">
          <span class="readiness-text">{{ readinessLabel }}</span>
          <span
            v-if="diagnostics.degraded_to_keyword"
            class="keyword-fallback-badge"
            >当前使用关键词搜索</span
          >
        </div>
      </div>

      <div class="status-indicators">
        <div class="indicator-row">
          <span class="indicator-label">语义检索状态</span>
          <span class="indicator-value" :class="readinessClass">{{
            readinessStatusText
          }}</span>
        </div>
        <div class="indicator-row">
          <span class="indicator-label">关键词降级 (fallback)</span>
          <span
            v-if="diagnostics.degraded_to_keyword"
            class="indicator-value fallback-on"
            >是</span
          >
          <span v-else class="indicator-value fallback-off">否</span>
        </div>
        <div class="indicator-row">
          <span class="indicator-label">运行时模型检查</span>
          <span
            v-if="runtimeChecked"
            class="indicator-value"
            :class="modelPassed ? 'check-pass' : 'check-fail'"
          >
            {{ modelPassed ? "已通过" : "未通过" }}
          </span>
          <span v-else class="indicator-value check-pending">未执行</span>
        </div>
      </div>

      <div
        v-if="diagnostics.degraded_to_keyword && diagnostics.degrade_reason"
        class="degrade-reason"
      >
        <span class="degrade-reason-label">降级原因：</span>
        <span class="degrade-reason-text">{{
          diagnostics.degrade_reason
        }}</span>
      </div>

      <div class="stats-grid">
        <div class="stat-item">
          <span class="stat-label">向量总数</span>
          <strong>{{ formatNumber(diagnostics.total_vectors) }}</strong>
        </div>
        <div class="stat-item">
          <span class="stat-label">索引类型</span>
          <strong>{{ diagnostics.index_type || "未知" }}</strong>
        </div>
        <div class="stat-item">
          <span class="stat-label">Embedding 模型</span>
          <strong>{{ diagnostics.embedding_model || "未知" }}</strong>
        </div>
        <div class="stat-item">
          <span class="stat-label">模型后端</span>
          <strong>{{ diagnostics.model_backend || "未加载" }}</strong>
        </div>
        <div class="stat-item">
          <span class="stat-label">计算设备</span>
          <strong>{{ diagnostics.device || "未知" }}</strong>
          <small v-if="diagnostics.gpu_name">{{ diagnostics.gpu_name }}</small>
        </div>
        <div class="stat-item">
          <span class="stat-label">索引目录</span>
          <strong class="path-text">{{
            diagnostics.index_dir || "data/vector_index"
          }}</strong>
        </div>
      </div>

      <div
        v-if="diagnostics.dependencies && diagnostics.dependencies.length"
        class="section"
      >
        <h4 class="section-title">📦 依赖状态</h4>
        <div class="dep-table">
          <div
            v-for="dep in diagnostics.dependencies"
            :key="dep.name"
            class="dep-row"
            :class="{ missing: !dep.available, required: dep.required }"
          >
            <span class="dep-name">{{ dep.name }}</span>
            <span class="dep-package">{{ dep.package }}</span>
            <span v-if="dep.version" class="dep-version">{{
              dep.version
            }}</span>
            <span class="dep-status" :class="dep.available ? 'ok' : 'fail'">
              {{ dep.available ? "✅" : "❌" }}
            </span>
            <span v-if="dep.required" class="dep-tag required-tag">必需</span>
            <span v-else class="dep-tag optional-tag">可选</span>
          </div>
        </div>
      </div>

      <div
        v-if="diagnostics.fix_suggestions && diagnostics.fix_suggestions.length"
        class="section"
      >
        <h4 class="section-title">🔧 修复建议</h4>
        <div class="suggestion-list">
          <div
            v-for="(sug, idx) in diagnostics.fix_suggestions"
            :key="idx"
            class="suggestion-row"
            :class="sug.severity"
          >
            <div class="suggestion-header">
              <span class="suggestion-severity">{{
                severityLabel(sug.severity)
              }}</span>
              <strong>{{ sug.title }}</strong>
            </div>
            <p class="suggestion-detail">{{ sug.detail }}</p>
            <code class="suggestion-fix">{{ sug.fix }}</code>
          </div>
        </div>
      </div>

      <div
        v-if="
          !diagnostics.fix_suggestions ||
          diagnostics.fix_suggestions.length === 0
        "
        class="diagnostics-all-clear"
      >
        ✅ 未发现任何问题，语义检索运行正常。
      </div>
    </template>
  </section>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import axios from "@/utils/axios";

const emit = defineEmits(["build-index"]);

const loading = ref(false);
const checkingModel = ref(false);
const diagnostics = ref(null);
const errorMessage = ref("");

const runtimeChecked = computed(() => {
  const rt = diagnostics.value?.runtime;
  return rt != null && rt.model_checked === true;
});

const modelPassed = computed(() => {
  const rt = diagnostics.value?.runtime;
  return rt != null && rt.semantic_search_ready === true;
});

const readinessClass = computed(() => {
  if (!diagnostics.value) return "";
  const r = diagnostics.value.readiness;
  if (r === "ready") return "ready";
  if (r === "degraded") return "degraded";
  if (r === "not_built") return "not-built";
  return "unavailable";
});

const readinessIcon = computed(() => {
  if (!diagnostics.value) return "";
  const r = diagnostics.value.readiness;
  if (r === "ready") return "✅";
  if (r === "degraded") return "⚠️";
  if (r === "not_built") return "📭";
  return "❌";
});

const readinessLabel = computed(() => {
  if (!diagnostics.value) return "";
  const r = diagnostics.value.readiness;
  if (r === "ready") return "语义检索就绪 — 向量索引和模型均正常";
  if (r === "degraded") return "语义检索降级 — 索引存在但模型未就绪";
  if (r === "not_built") return "索引未构建 — 尚未创建向量索引";
  return "语义检索不可用 — 依赖缺失或索引损坏";
});

const readinessStatusText = computed(() => {
  if (!diagnostics.value) return "未检查";
  const r = diagnostics.value.readiness;
  if (r === "ready") return "可用";
  if (r === "degraded") return "降级";
  if (r === "not_built") return "未构建";
  return "异常";
});

function formatNumber(n) {
  if (n == null) return "0";
  return Number(n).toLocaleString();
}

function severityLabel(severity) {
  const map = {
    critical: "🔴 阻断",
    error: "🟠 错误",
    warning: "🟡 警告",
    info: "🔵 提示",
  };
  return map[severity] || severity;
}

async function loadDiagnostics(checkModel = false) {
  loading.value = true;
  errorMessage.value = "";
  try {
    const { data } = await axios.get("/references/vector-diagnostics", {
      params: { check_model: checkModel },
    });
    if (data.success) {
      diagnostics.value = data.data;
    }
  } catch (err) {
    errorMessage.value =
      "加载诊断失败: " + (err.response?.data?.detail || "未知错误");
    console.error("诊断加载失败:", err);
  } finally {
    loading.value = false;
  }
}

async function runModelCheck() {
  checkingModel.value = true;
  errorMessage.value = "";
  try {
    await loadDiagnostics(true);
  } finally {
    checkingModel.value = false;
  }
}

onMounted(() => {
  loadDiagnostics();
});
</script>

<style scoped>
.vector-diagnostics {
  margin-bottom: 20px;
}

.diagnostics-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.diagnostics-header h3 {
  margin: 0 0 4px 0;
}

.diagnostics-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-actions {
  display: flex;
  gap: 6px;
}

.diagnostics-empty {
  padding: 24px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-error {
  padding: 12px;
  color: var(--cinnabar-light);
  background: rgba(201, 64, 50, 0.1);
  border: 1px solid var(--cinnabar-light);
  border-radius: 4px;
  margin-bottom: 12px;
  font-size: 13px;
}

.diagnostics-all-clear {
  padding: 16px;
  text-align: center;
  color: var(--jade-light);
  font-size: 13px;
  background: rgba(71, 161, 111, 0.08);
  border-radius: 4px;
}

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
.indicator-value.fallback-off {
  color: var(--jade-light);
}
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

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 10px;
  margin-bottom: 20px;
}

.stat-item {
  background: rgba(0, 0, 0, 0.2);
  padding: 10px 12px;
  border-radius: 4px;
  border: 1px solid var(--border-gold);
}

.stat-label {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-bottom: 4px;
}

.stat-item strong {
  display: block;
  font-size: 15px;
  color: var(--paper-white);
}

.stat-item small {
  display: block;
  font-size: 11px;
  color: var(--ink-light);
  margin-top: 2px;
}

.path-text {
  font-size: 12px !important;
  word-break: break-all;
}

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

.dep-status.ok {
  text-align: center;
}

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
