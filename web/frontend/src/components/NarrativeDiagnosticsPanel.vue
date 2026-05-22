<template>
  <section class="narrative-diagnostics gothic-card" aria-label="Narrative OS diagnostics">
    <div class="diagnostics-header">
      <div>
        <h3 class="cinnabar-text">叙事上下文诊断</h3>
        <p>只读汇总 Narrative OS 证据、审计趋势、上下文门槛和 prompt 预览元数据</p>
      </div>
      <button
        class="btn-gothic btn-small"
        :disabled="loading"
        data-testid="narrative-refresh"
        @click="loadDiagnostics"
      >
        {{ loading ? "加载中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && !loaded" class="diagnostics-empty">
      正在加载叙事诊断...
    </div>
    <div v-else-if="errorMessage" class="diagnostics-error">
      {{ errorMessage }}
    </div>

    <template v-if="loaded">
      <div
        class="readiness-banner"
        :class="readiness.ready ? 'ready' : 'blocked'"
        data-testid="narrative-readiness"
      >
        <strong>{{ readinessLabel }}</strong>
        <span>{{ readiness.decision || "unknown" }}</span>
      </div>

      <div class="go-no-go-panel" :class="goNoGoReady ? 'ready' : 'blocked'" data-testid="narrative-go-no-go">
        <div class="go-no-go-head">
          <div>
            <strong>{{ goNoGoTitle }}</strong>
            <small v-if="latestSnapshot">最近留痕: {{ latestSnapshot.decision }}</small>
          </div>
          <div class="go-no-go-actions">
            <span>{{ goNoGoReady ? "GO" : "NO-GO" }}</span>
            <button
              class="btn-gothic btn-small"
              :disabled="snapshotSaving"
              data-testid="narrative-save-go-no-go"
              @click="saveGoNoGoSnapshot"
            >
              {{ snapshotSaving ? "保存中..." : "保存留痕" }}
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="exportingSnapshot || !latestSnapshot"
              data-testid="narrative-export-md"
              @click="exportSnapshot('md')"
            >
              MD
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="exportingSnapshot || !latestSnapshot"
              data-testid="narrative-export-json"
              @click="exportSnapshot('json')"
            >
              JSON
            </button>
          </div>
        </div>
        <p v-if="snapshotMessage" class="snapshot-message" data-testid="narrative-snapshot-message">
          {{ snapshotMessage }}
        </p>
        <div class="go-no-go-list">
          <div
            v-for="item in goNoGoItems"
            :key="item.code"
            class="go-no-go-item"
            :class="item.passed ? 'passed' : 'failed'"
          >
            <span>{{ item.passed ? "通过" : "待处理" }}</span>
            <div>
              <strong>{{ item.label }}</strong>
              <small>{{ item.detail }}</small>
            </div>
          </div>
        </div>
      </div>

      <div class="stats-grid" data-testid="narrative-stats">
        <div class="stat-item">
          <span>场景</span>
          <strong>{{ diagnostics.summary?.scenes || 0 }}</strong>
        </div>
        <div class="stat-item">
          <span>事件</span>
          <strong>{{ diagnostics.summary?.events || 0 }}</strong>
        </div>
        <div class="stat-item">
          <span>审计</span>
          <strong>{{ trend.audit_count || 0 }}</strong>
        </div>
        <div class="stat-item">
          <span>覆盖率</span>
          <strong>{{ percent(trend.summary?.avg_evidence_coverage) }}</strong>
        </div>
        <div class="stat-item">
          <span>Prompt tokens</span>
          <strong>{{ promptPreview.summary?.estimated_total_tokens || 0 }}</strong>
        </div>
        <div class="stat-item">
          <span>Prompt sections</span>
          <strong>{{ promptPreview.summary?.section_count || 0 }}</strong>
        </div>
      </div>

      <div class="guard-strip" data-testid="narrative-guards">
        <span>正文: {{ yesNo(hasContent) }}</span>
        <span>LLM 调用: {{ yesNo(hasLlmCalls) }}</span>
        <span>改写生成 prompt: {{ yesNo(promptPreview.default_generation_prompt_changed) }}</span>
        <span>接入生成: {{ yesNo(promptPreview.enabled_for_generation) }}</span>
      </div>

      <div
        class="shadow-prompt-panel"
        :class="shadowPromptLatest?.ready ? 'ready' : 'blocked'"
        data-testid="narrative-shadow-prompt-panel"
      >
        <div class="shadow-prompt-head">
          <div>
            <strong>Shadow prompt audit</strong>
            <p>metadata-only; no LLM calls; generation remains disabled</p>
          </div>
          <div class="shadow-prompt-actions">
            <span>{{ shadowPromptLatest?.decision || "not_run" }}</span>
            <button
              class="btn-gothic btn-small"
              :disabled="shadowPromptRunning"
              data-testid="narrative-run-shadow-prompt"
              @click="runShadowPromptAudit"
            >
              {{ shadowPromptRunning ? "running..." : "run audit" }}
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="shadowPromptExporting || !shadowPromptLatest"
              data-testid="narrative-shadow-prompt-export-md"
              @click="exportShadowPromptAudit('md')"
            >
              MD
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="shadowPromptExporting || !shadowPromptLatest"
              data-testid="narrative-shadow-prompt-export-json"
              @click="exportShadowPromptAudit('json')"
            >
              JSON
            </button>
          </div>
        </div>
        <p v-if="shadowPromptMessage" class="snapshot-message" data-testid="narrative-shadow-prompt-message">
          {{ shadowPromptMessage }}
        </p>
        <div class="shadow-prompt-stats">
          <span>audits {{ shadowPromptTrend.audit_count || 0 }}</span>
          <span>chapters {{ shadowPromptTrend.chapter_count || 0 }}</span>
          <span>ratio {{ shadowPromptRatio }}</span>
          <span>warnings {{ shadowPromptLatest?.summary?.warning_count || 0 }}</span>
        </div>
        <div v-if="shadowPromptChecklist.length" class="go-no-go-list">
          <div
            v-for="item in shadowPromptChecklist"
            :key="item.code"
            class="go-no-go-item"
            :class="item.passed ? 'passed' : 'failed'"
          >
            <span>{{ item.passed ? "pass" : "check" }}</span>
            <div>
              <strong>{{ item.label }}</strong>
              <small>{{ item.detail }}</small>
            </div>
          </div>
        </div>
      </div>

      <div class="drill-panel" data-testid="narrative-drill-panel">
        <div class="drill-head">
          <div>
            <strong>章节范围审计</strong>
            <p>显式运行 metadata-only drill；最多 20 章，会持久化 audit，不调用 LLM。</p>
          </div>
          <button
            class="btn-gothic btn-small"
            :disabled="drillRunning || !canRunDrill"
            data-testid="narrative-run-drill"
            @click="runDrill"
          >
            {{ drillRunning ? "运行中..." : "运行 drill" }}
          </button>
        </div>
        <div class="drill-inputs">
          <label>
            起始章
            <input
              v-model.number="drillStartChapter"
              data-testid="narrative-drill-start"
              type="number"
              min="1"
            />
          </label>
          <label>
            结束章
            <input
              v-model.number="drillEndChapter"
              data-testid="narrative-drill-end"
              type="number"
              min="1"
            />
          </label>
          <label>
            证据上限
            <input
              v-model.number="drillEvidenceLimit"
              data-testid="narrative-drill-evidence-limit"
              type="number"
              min="1"
              max="20"
            />
          </label>
        </div>
        <p v-if="drillValidationMessage" class="drill-warning" data-testid="narrative-drill-validation">
          {{ drillValidationMessage }}
        </p>
        <p v-if="drillErrorMessage" class="drill-error" data-testid="narrative-drill-error">
          {{ drillErrorMessage }}
        </p>
        <div v-if="drillResult" class="drill-result" data-testid="narrative-drill-result">
          <span>章节 {{ drillResult.start_chapter }}-{{ drillResult.end_chapter }}</span>
          <span>{{ drillResult.chapter_count || 0 }} 章</span>
          <span>audit {{ drillResult.summary?.audit_ids?.length || 0 }}</span>
          <span>覆盖率 {{ percent(drillResult.summary?.avg_evidence_coverage) }}</span>
          <span>LLM {{ yesNo(drillResult.llm_calls) }}</span>
        </div>
      </div>

      <div v-if="blockerItems.length" class="issue-list" data-testid="narrative-blockers">
        <div v-for="item in blockerItems" :key="itemKey(item)" class="issue-row blocker">
          <strong>{{ item.code || item.type || "blocker" }}</strong>
          <p>{{ item.message || item.reason || item.detail || "需要复核叙事上下文门槛" }}</p>
        </div>
      </div>

      <div v-if="warningItems.length" class="issue-list" data-testid="narrative-warnings">
        <div v-for="item in warningItems" :key="itemKey(item)" class="issue-row warning">
          <strong>{{ item.code || item.type || "warning" }}</strong>
          <p>{{ item.message || item.reason || item.detail || "存在叙事上下文警告" }}</p>
        </div>
      </div>

      <div v-if="promptPreview.sections?.length" class="section-list" data-testid="narrative-prompt-sections">
        <div v-for="section in promptPreview.sections" :key="section.name" class="section-row">
          <div>
            <strong>{{ section.name }}</strong>
            <small>{{ section.source }}</small>
          </div>
          <span>{{ section.item_count || 0 }} 项 / {{ section.estimated_tokens || 0 }} tokens</span>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import axios from "../utils/axios";

const props = defineProps({
  novelId: {
    type: String,
    required: true,
  },
});

const loading = ref(false);
const loaded = ref(false);
const drillRunning = ref(false);
const shadowPromptRunning = ref(false);
const snapshotSaving = ref(false);
const exportingSnapshot = ref(false);
const shadowPromptExporting = ref(false);
const errorMessage = ref("");
const drillErrorMessage = ref("");
const snapshotMessage = ref("");
const shadowPromptMessage = ref("");
const diagnostics = ref({});
const readiness = ref({});
const trend = ref({});
const promptPreview = ref({});
const goNoGoSnapshot = ref({});
const snapshots = ref([]);
const shadowPromptLatest = ref(null);
const shadowPromptTrend = ref({});
const drillResult = ref(null);
const drillStartChapter = ref(1);
const drillEndChapter = ref(3);
const drillEvidenceLimit = ref(8);

const readinessLabel = computed(() =>
  readiness.value.ready ? "可进入旁路实验复核" : "暂不满足上下文包门槛",
);
const blockerItems = computed(() => [
  ...(readiness.value.blockers || []),
  ...(promptPreview.value.blockers || []),
]);
const warningItems = computed(() => [
  ...(readiness.value.warnings || []),
  ...(trend.value.warnings || []),
  ...(promptPreview.value.warnings || []),
]);
const hasContent = computed(
  () =>
    diagnostics.value.content_included ||
    readiness.value.content_included ||
    trend.value.content_included ||
    promptPreview.value.content_included,
);
const hasLlmCalls = computed(() => promptPreview.value.llm_calls);
const goNoGoItems = computed(() => goNoGoSnapshot.value.checklist || []);
const goNoGoReady = computed(() => goNoGoSnapshot.value.ready === true);
const goNoGoTitle = computed(() =>
  goNoGoReady.value ? "可进入旁路 shadow prompt 人工复核" : "暂不建议进入旁路 shadow prompt",
);
const latestSnapshot = computed(() => snapshots.value[0] || null);
const shadowPromptChecklist = computed(() => shadowPromptLatest.value?.checklist || []);
const shadowPromptRatio = computed(() => {
  const value =
    shadowPromptLatest.value?.summary?.token_ratio ??
    shadowPromptTrend.value?.summary?.avg_token_ratio;
  return value == null ? "0" : String(value);
});
const drillRangeSize = computed(() => {
  const start = Number(drillStartChapter.value);
  const end = Number(drillEndChapter.value);
  if (!Number.isFinite(start) || !Number.isFinite(end)) return 0;
  return end - start + 1;
});
const drillValidationMessage = computed(() => {
  const start = Number(drillStartChapter.value);
  const end = Number(drillEndChapter.value);
  const evidenceLimit = Number(drillEvidenceLimit.value);
  if (!Number.isInteger(start) || start < 1) return "起始章必须大于等于 1。";
  if (!Number.isInteger(end) || end < 1) return "结束章必须大于等于 1。";
  if (end < start) return "结束章不能小于起始章。";
  if (drillRangeSize.value > 20) return "单次 drill 最多 20 章。";
  if (!Number.isInteger(evidenceLimit) || evidenceLimit < 1 || evidenceLimit > 20) {
    return "证据上限必须在 1-20 之间。";
  }
  return "";
});
const canRunDrill = computed(() => !drillValidationMessage.value && props.novelId);

function yesNo(value) {
  return value ? "是" : "否";
}

function percent(value) {
  if (value == null) return "0%";
  return `${Math.round(Number(value) * 100)}%`;
}

function itemKey(item) {
  return `${item.code || item.type || "item"}-${item.message || item.reason || item.detail || ""}`;
}

async function loadDiagnostics() {
  if (!props.novelId) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const [
      diagnosticsResp,
      readinessResp,
      trendResp,
      promptResp,
      goNoGoResp,
      snapshotsResp,
      shadowPromptLatestResp,
      shadowPromptTrendResp,
    ] = await Promise.all([
      axios.get(`/novels/${props.novelId}/narrative-diagnostics`, {
        params: { recent_limit: 3 },
        silent: true,
      }),
      axios.get(`/novels/${props.novelId}/narrative-context-pack-readiness`, {
        silent: true,
      }),
      axios.get(`/novels/${props.novelId}/narrative-context-shadow/trend`, {
        params: { limit: 20 },
        silent: true,
      }),
      axios.get(`/novels/${props.novelId}/narrative-prompt-assembly-preview`, {
        silent: true,
      }),
      axios.get(`/novels/${props.novelId}/narrative-go-no-go`, {
        silent: true,
      }),
      axios.get(`/novels/${props.novelId}/narrative-go-no-go/snapshots`, {
        params: { limit: 5 },
        silent: true,
      }),
      axios
        .get(`/novels/${props.novelId}/narrative-shadow-prompt-audit`, {
          silent: true,
        })
        .catch((error) => {
          if (error.response?.status === 404) return { data: { data: null } };
          throw error;
        }),
      axios.get(`/novels/${props.novelId}/narrative-shadow-prompt-audit/trend`, {
        params: { limit: 20 },
        silent: true,
      }).catch((error) => {
        if (error.response?.status === 404) {
          return {
            data: {
              data: {
                content_included: false,
                audit_count: 0,
                chapter_count: 0,
                summary: {},
                recent_audits: [],
              },
            },
          };
        }
        throw error;
      }),
    ]);
    diagnostics.value = diagnosticsResp.data?.data || {};
    readiness.value = readinessResp.data?.data || {};
    trend.value = trendResp.data?.data || {};
    promptPreview.value = promptResp.data?.data || {};
    goNoGoSnapshot.value = goNoGoResp.data?.data || {};
    snapshots.value = snapshotsResp.data?.data?.snapshots || [];
    shadowPromptLatest.value = shadowPromptLatestResp.data?.data || null;
    shadowPromptTrend.value = shadowPromptTrendResp.data?.data || {};
    loaded.value = true;
  } catch (error) {
    errorMessage.value =
      "加载叙事诊断失败: " + (error.response?.data?.detail || error.message || "未知错误");
  } finally {
    loading.value = false;
  }
}

async function saveGoNoGoSnapshot() {
  if (!props.novelId || snapshotSaving.value) return;
  snapshotSaving.value = true;
  snapshotMessage.value = "";
  try {
    const { data } = await axios.post(
      `/novels/${props.novelId}/narrative-go-no-go`,
      null,
      { silent: true },
    );
    goNoGoSnapshot.value = data?.data || {};
    snapshotMessage.value = `已保存 ${goNoGoSnapshot.value.decision || "snapshot"}`;
    await loadDiagnostics();
  } catch (error) {
    snapshotMessage.value =
      "保存失败: " + (error.response?.data?.detail || error.message || "未知错误");
  } finally {
    snapshotSaving.value = false;
  }
}

async function runShadowPromptAudit() {
  if (!props.novelId || shadowPromptRunning.value) return;
  shadowPromptRunning.value = true;
  shadowPromptMessage.value = "";
  try {
    const { data } = await axios.post(
      `/novels/${props.novelId}/narrative-shadow-prompt-audit`,
      null,
      {
        params: {
          evidence_limit: Number(drillEvidenceLimit.value),
        },
        silent: true,
      },
    );
    shadowPromptLatest.value = data?.data || null;
    shadowPromptMessage.value = `saved ${shadowPromptLatest.value?.decision || "audit"}`;
    await loadDiagnostics();
  } catch (error) {
    shadowPromptMessage.value =
      "audit failed: " + (error.response?.data?.detail || error.message || "unknown error");
  } finally {
    shadowPromptRunning.value = false;
  }
}

async function exportShadowPromptAudit(format) {
  if (!props.novelId || shadowPromptExporting.value || !shadowPromptLatest.value) return;
  shadowPromptExporting.value = true;
  shadowPromptMessage.value = "";
  try {
    const { data } = await axios.get(
      `/novels/${props.novelId}/narrative-shadow-prompt-audit/export`,
      {
        params: { format },
        silent: true,
      },
    );
    const payload = data?.data || {};
    const downloaded = downloadText(
      payload.content || "",
      payload.filename || `narrative-shadow-prompt-audit.${format}`,
      payload.content_type || "text/plain",
    );
    shadowPromptMessage.value = `exported ${payload.format || format}${downloaded ? "" : "; copy from response"}`;
  } catch (error) {
    shadowPromptMessage.value =
      "export failed: " + (error.response?.data?.detail || error.message || "unknown error");
  } finally {
    shadowPromptExporting.value = false;
  }
}

async function exportSnapshot(format) {
  if (!props.novelId || exportingSnapshot.value || !latestSnapshot.value) return;
  exportingSnapshot.value = true;
  snapshotMessage.value = "";
  try {
    const { data } = await axios.get(
      `/novels/${props.novelId}/narrative-go-no-go/export`,
      {
        params: { format },
        silent: true,
      },
    );
    const payload = data?.data || {};
    const downloaded = downloadText(payload.content || "", payload.filename || `narrative-go-no-go.${format}`, payload.content_type || "text/plain");
    snapshotMessage.value = `已导出 ${payload.format || format}${downloaded ? "" : "，请从响应内容复制"}`;
  } catch (error) {
    snapshotMessage.value =
      "导出失败: " + (error.response?.data?.detail || error.message || "未知错误");
  } finally {
    exportingSnapshot.value = false;
  }
}

function downloadText(content, filename, contentType) {
  if (
    typeof window === "undefined" ||
    typeof Blob === "undefined" ||
    typeof URL === "undefined" ||
    typeof URL.createObjectURL !== "function"
  ) {
    return false;
  }
  const blob = new Blob([content], { type: contentType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  return true;
}

async function runDrill() {
  if (!canRunDrill.value || drillRunning.value) return;
  drillRunning.value = true;
  drillErrorMessage.value = "";
  try {
    const { data } = await axios.get(
      `/novels/${props.novelId}/narrative-context-shadow/drill`,
      {
        params: {
          start_chapter: Number(drillStartChapter.value),
          end_chapter: Number(drillEndChapter.value),
          evidence_limit: Number(drillEvidenceLimit.value),
        },
        silent: true,
      },
    );
    drillResult.value = data?.data || null;
    await loadDiagnostics();
  } catch (error) {
    drillErrorMessage.value =
      "运行 drill 失败: " + (error.response?.data?.detail || error.message || "未知错误");
  } finally {
    drillRunning.value = false;
  }
}

watch(
  () => props.novelId,
  () => {
    loaded.value = false;
    diagnostics.value = {};
    readiness.value = {};
    trend.value = {};
    promptPreview.value = {};
    goNoGoSnapshot.value = {};
    snapshots.value = [];
    shadowPromptLatest.value = null;
    shadowPromptTrend.value = {};
    drillResult.value = null;
    drillErrorMessage.value = "";
    snapshotMessage.value = "";
    shadowPromptMessage.value = "";
    loadDiagnostics();
  },
);

onMounted(loadDiagnostics);
</script>

<style scoped>
.narrative-diagnostics {
  margin-bottom: 20px;
}

.diagnostics-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 16px;
}

.diagnostics-header h3,
.diagnostics-header p {
  margin: 0;
}

.diagnostics-header p,
.diagnostics-empty {
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-empty {
  padding: 24px;
  text-align: center;
}

.diagnostics-error {
  padding: 12px;
  color: var(--cinnabar-light);
  background: rgba(201, 64, 50, 0.1);
  border: 1px solid var(--cinnabar-light);
  border-radius: 4px;
  font-size: 13px;
}

.readiness-banner {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 14px;
  border-radius: 4px;
  margin-bottom: 14px;
  font-size: 14px;
}

.readiness-banner.ready {
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.12);
  border: 1px solid var(--jade-light);
}

.readiness-banner.blocked {
  color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.12);
  border: 1px solid var(--gold-accent);
}

.go-no-go-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.go-no-go-panel.ready {
  border: 1px solid rgba(71, 161, 111, 0.45);
}

.go-no-go-panel.blocked {
  border: 1px solid rgba(212, 168, 67, 0.35);
}

.go-no-go-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.go-no-go-head div {
  display: grid;
  gap: 2px;
}

.go-no-go-head small {
  color: var(--ink-light);
  font-size: 12px;
}

.go-no-go-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.go-no-go-actions span {
  color: var(--gold-light);
  font-weight: 700;
  letter-spacing: 0;
}

.snapshot-message {
  margin: 0;
  color: var(--jade-light);
  font-size: 12px;
}

.go-no-go-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.go-no-go-item {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  padding: 8px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.go-no-go-item > span {
  flex: 0 0 auto;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.go-no-go-item.passed > span {
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.12);
}

.go-no-go-item.failed > span {
  color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.12);
}

.go-no-go-item div {
  display: grid;
  gap: 2px;
}

.go-no-go-item small {
  color: var(--ink-light);
  font-size: 12px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}

.stat-item {
  display: grid;
  gap: 4px;
  padding: 10px;
  background: rgba(0, 0, 0, 0.12);
  border: 1px solid rgba(212, 168, 67, 0.18);
  border-radius: 4px;
}

.stat-item span,
.section-row small {
  color: var(--ink-light);
  font-size: 12px;
}

.stat-item strong {
  color: var(--gold-light);
  font-size: 16px;
}

.guard-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.guard-strip span {
  padding: 4px 8px;
  border-radius: 4px;
  background: rgba(71, 161, 111, 0.1);
  color: var(--jade-light);
  font-size: 12px;
}

.drill-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border: 1px solid rgba(212, 168, 67, 0.18);
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.shadow-prompt-panel {
  display: grid;
  gap: 10px;
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.shadow-prompt-panel.ready {
  border: 1px solid rgba(71, 161, 111, 0.45);
}

.shadow-prompt-panel.blocked {
  border: 1px solid rgba(212, 168, 67, 0.35);
}

.shadow-prompt-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.shadow-prompt-head p {
  margin: 4px 0 0;
  color: var(--ink-light);
  font-size: 12px;
}

.shadow-prompt-actions,
.shadow-prompt-stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.shadow-prompt-actions > span,
.shadow-prompt-stats span {
  padding: 4px 8px;
  border-radius: 4px;
  color: var(--jade-light);
  background: rgba(71, 161, 111, 0.1);
  font-size: 12px;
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

.issue-list,
.section-list {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.issue-row,
.section-row {
  padding: 10px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.issue-row.blocker {
  border-left: 3px solid var(--cinnabar-light);
}

.issue-row.warning {
  border-left: 3px solid var(--gold-accent);
}

.issue-row p {
  margin: 4px 0 0;
  color: var(--ink-light);
  font-size: 13px;
}

.section-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.section-row div {
  display: grid;
  gap: 2px;
}

.section-row span {
  color: var(--gold-light);
  font-size: 13px;
  white-space: nowrap;
}

@media (max-width: 760px) {
  .diagnostics-header,
  .readiness-banner,
  .shadow-prompt-head,
  .drill-head,
  .section-row {
    flex-direction: column;
  }

  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .go-no-go-list {
    grid-template-columns: 1fr;
  }

  .drill-inputs {
    grid-template-columns: 1fr;
  }
}
</style>
