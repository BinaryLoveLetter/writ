<template>
  <section class="publish-readiness gothic-card" aria-label="发布就绪检查">
    <div class="readiness-header">
      <div>
        <h3 class="cinnabar-text">发布就绪检查</h3>
        <p>离线门槛、阻断项和发布前修复建议</p>
      </div>
      <div class="readiness-actions">
        <button
          class="btn-gothic btn-small"
          data-testid="readiness-threshold-toggle"
          aria-label="查看发布门槛"
          @click="showThresholds = !showThresholds"
        >
          {{ showThresholds ? "收起门槛" : "查看门槛" }}
        </button>
        <button
          class="btn-gothic btn-small"
          data-testid="readiness-calibration-toggle"
          aria-label="记录校准"
          @click="showCalibration = !showCalibration"
        >
          {{ showCalibration ? "收起校准" : "记录校准" }}
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="loading"
          aria-label="刷新发布就绪检查"
          @click="loadReadiness"
        >
          {{ loading ? "检查中..." : "刷新" }}
        </button>
      </div>
    </div>

    <div v-if="loading && !readiness" class="readiness-empty">
      正在加载发布就绪数据...
    </div>
    <div v-else-if="errorMessage" class="readiness-error">
      {{ errorMessage }}
    </div>

    <template v-if="readiness">
      <div class="readiness-overview">
        <div
          class="score-card"
          :class="{ passed: readiness.passed, failed: !readiness.passed }"
          data-testid="readiness-status"
        >
          <span class="score-number">{{ readiness.score ?? 0 }}</span>
          <span class="score-label">/100</span>
          <span class="status-badge">{{
            readiness.passed ? "已通过" : "未通过"
          }}</span>
        </div>
        <div class="summary-grid">
          <div class="summary-item">
            <span class="summary-label">完成进度</span>
            <strong>{{ formatNumber(summary.progress_pct) }}%</strong>
            <small
              >{{ summary.written_chapters || 0 }}/{{
                summary.target_chapters || 0
              }}
              章</small
            >
          </div>
          <div class="summary-item">
            <span class="summary-label">健康分</span>
            <strong>{{ formatNumber(summary.overall_health) }}</strong>
            <small
              >钩子 {{ formatNumber(summary.hook_rate) }}% / 冲突
              {{ formatNumber(summary.conflict_rate) }}%</small
            >
          </div>
          <div class="summary-item">
            <span class="summary-label">素材覆盖</span>
            <strong>{{ summary.character_count || 0 }} 人物</strong>
            <small
              >{{ summary.outline_count || 0 }} 大纲 /
              {{ summary.self_check_count || 0 }} 自检</small
            >
          </div>
          <div class="summary-item">
            <span class="summary-label">风险数量</span>
            <strong>{{ summary.blockers || 0 }} 阻断</strong>
            <small
              >{{ summary.warnings || 0 }} 警告 / 平均套路
              {{ formatNumber(summary.avg_slop_score) }}</small
            >
          </div>
        </div>
      </div>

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
              <span class="issue-severity">{{
                severityText(issue.severity)
              }}</span>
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

    <div
      v-if="manualReviewPlan"
      class="manual-review-block"
      data-testid="manual-review-plan"
    >
      <div class="threshold-head">
        <h4>人工抽样复核</h4>
        <span>{{
          manualReviewPlan.content_included ? "包含正文" : "不保存正文"
        }}</span>
      </div>
      <div class="manual-review-summary">
        <span
          >建议结论：{{
            verdictText(manualReviewPlan.recommended_verdict)
          }}</span
        >
        <span>抽样 {{ manualReviewPlan.summary?.sample_count || 0 }} 章</span>
        <span>{{ manualReviewPlan.summary?.warnings || 0 }} 警告</span>
      </div>
      <div v-if="sampleChapters.length" class="sample-list">
        <button
          v-for="chapter in sampleChapters"
          :key="chapter.chapter_number"
          class="sample-row"
          data-testid="manual-review-sample"
          :aria-label="`抽看第${chapter.chapter_number}章`"
          @click="$emit('open-chapter-number', chapter.chapter_number)"
        >
          <strong>#{{ chapter.chapter_number }} {{ chapter.title }}</strong>
          <span>{{ chapter.word_count || 0 }} 字</span>
          <small>{{ chapter.reasons?.map(reasonText).join("、") }}</small>
        </button>
      </div>
      <div class="manual-checklist">
        <div v-for="item in manualReviewPlan.checklist" :key="item">
          {{ item }}
        </div>
      </div>
      <div class="recommended-tags">
        <span v-for="tag in manualReviewPlan.recommended_tags" :key="tag">{{
          tag
        }}</span>
      </div>
      <button
        class="btn-gothic btn-primary btn-small"
        data-testid="manual-review-apply"
        @click="applyManualReviewPlan"
      >
        使用建议填入校准
      </button>
    </div>

    <div
      v-if="showThresholds"
      class="threshold-block"
      data-testid="readiness-thresholds"
    >
      <div class="threshold-head">
        <h4>门槛说明</h4>
        <span>{{ thresholds?.llm_calls ? "会调用 LLM" : "不调用 LLM" }}</span>
      </div>
      <div v-if="thresholdLoading" class="readiness-empty">正在加载门槛...</div>
      <div v-else class="threshold-list">
        <div
          v-for="item in thresholdItems"
          :key="item.name || item.issue_code"
          class="threshold-row"
        >
          <div>
            <strong>{{ item.name || item.issue_code }}</strong>
            <p>{{ item.meaning }}</p>
          </div>
          <span>{{ thresholdValue(item) }}</span>
        </div>
      </div>
    </div>

    <div
      v-if="showCalibration"
      class="calibration-block"
      data-testid="readiness-calibration-form"
    >
      <div class="threshold-head">
        <h4>样本校准记录</h4>
        <span>不保存正文或密钥</span>
      </div>
      <div class="calibration-grid">
        <label>
          <span>人工结论</span>
          <select
            v-model="calibrationForm.manual_verdict"
            data-testid="calibration-verdict"
          >
            <option value="pass">可发布</option>
            <option value="needs_edit">需修改</option>
            <option value="reject">不可发布</option>
          </select>
        </label>
        <label>
          <span>复核人</span>
          <input
            v-model="calibrationForm.reviewer"
            data-testid="calibration-reviewer"
            placeholder="可留空"
          />
        </label>
        <label class="wide">
          <span>问题标签</span>
          <input
            v-model="calibrationTagsText"
            data-testid="calibration-tags"
            placeholder="例如：节奏慢, 人设弱, 结尾钩子不足"
          />
        </label>
        <label class="wide">
          <span>备注</span>
          <textarea
            v-model="calibrationForm.notes"
            data-testid="calibration-notes"
            rows="3"
            placeholder="只记录校准结论，不粘贴正文片段"
          ></textarea>
        </label>
      </div>
      <div class="calibration-actions">
        <button
          class="btn-gothic btn-primary btn-small"
          data-testid="calibration-submit"
          :disabled="calibrationSaving || !readiness"
          @click="saveCalibration"
        >
          {{ calibrationSaving ? "保存中..." : "保存校准" }}
        </button>
        <span
          v-if="calibrationSaved"
          class="calibration-saved"
          data-testid="calibration-saved"
          >已保存校准记录</span
        >
      </div>

      <div
        v-if="calibrationReport"
        class="calibration-report"
        data-testid="calibration-report"
      >
        <div class="threshold-head">
          <h4>校准摘要</h4>
          <span>{{ calibrationReport.total_records || 0 }} 条记录</span>
        </div>
        <div class="calibration-metrics">
          <span
            >人工可发布 {{ calibrationReport.verdict_counts?.pass || 0 }}</span
          >
          <span
            >需修改
            {{ calibrationReport.verdict_counts?.needs_edit || 0 }}</span
          >
          <span
            >不可发布 {{ calibrationReport.verdict_counts?.reject || 0 }}</span
          >
          <span
            >平均差异
            {{ formatNumber(calibrationReport.score_delta_avg || 0) }}</span
          >
        </div>
        <div
          v-if="calibrationReport.threshold_advice?.length"
          class="calibration-advice"
        >
          <div
            v-for="item in calibrationReport.threshold_advice"
            :key="item.message"
            :class="item.level"
          >
            {{ item.message }}
          </div>
        </div>
        <div
          v-if="calibrationReport.records?.length"
          class="calibration-records"
        >
          <div
            v-for="record in calibrationReport.records.slice(0, 3)"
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
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const props = defineProps({
  novelId: { type: String, default: "" },
});

defineEmits(["open-chapter-number"]);

const readiness = ref(null);
const thresholds = ref(null);
const loading = ref(false);
const thresholdLoading = ref(false);
const manualReviewLoading = ref(false);
const showThresholds = ref(false);
const showCalibration = ref(false);
const calibrationSaving = ref(false);
const calibrationSaved = ref(false);
const calibrationReport = ref(null);
const manualReviewPlan = ref(null);
const calibrationTagsText = ref("");
const calibrationForm = ref({
  manual_verdict: "needs_edit",
  reviewer: "",
  notes: "",
});
const errorMessage = ref("");

const summary = computed(() => readiness.value?.summary || {});
const issues = computed(() => readiness.value?.issues || []);
const sampleChapters = computed(
  () => manualReviewPlan.value?.sample_chapters || [],
);
const thresholdItems = computed(() => [
  ...(thresholds.value?.thresholds || []),
  ...(thresholds.value?.fixed_checks || []),
]);

function formatNumber(value) {
  const number = Number(value || 0);
  return Number.isInteger(number) ? String(number) : number.toFixed(1);
}

function severityText(severity) {
  const labels = {
    blocker: "阻断",
    warning: "警告",
    info: "提示",
  };
  return labels[severity] || severity || "未知";
}

function issueKey(issue) {
  return `${issue.code}-${issue.chapter_number || "all"}-${issue.message}`;
}

function thresholdValue(item) {
  if (Object.prototype.hasOwnProperty.call(item, "value")) {
    return `${item.value} ${item.unit || ""}`.trim();
  }
  return item.severity || "";
}

function verdictText(verdict) {
  return (
    {
      pass: "可发布",
      needs_edit: "需修改",
      reject: "不可发布",
    }[verdict] ||
    verdict ||
    "未知"
  );
}

function reasonText(reason) {
  const labels = {
    "sample.baseline": "基线抽样",
    "chapter.low_word_count": "章节偏短",
    "rhythm.low_hook_rate": "结尾钩子",
    "rhythm.low_conflict_rate": "冲突不足",
    "self_checks.incomplete": "自检缺失",
    "outlines.missing_for_written": "大纲缺失",
  };
  return labels[reason] || reason;
}

async function loadReadiness() {
  if (!props.novelId) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await axios.get(`/novels/${props.novelId}/publish-readiness`);
    readiness.value = res.data.data || res.data;
    await loadManualReviewPlan();
  } catch (error) {
    console.error("加载发布就绪检查失败:", error);
    errorMessage.value = "发布就绪检查加载失败";
    showToast("发布就绪检查加载失败", "warning");
  } finally {
    loading.value = false;
  }
}

async function loadManualReviewPlan() {
  if (!props.novelId || manualReviewLoading.value) return;
  manualReviewLoading.value = true;
  try {
    const res = await axios.get(
      `/novels/${props.novelId}/publish-manual-review-plan`,
    );
    manualReviewPlan.value = res.data.data || res.data;
  } catch (error) {
    console.error("加载人工抽样复核计划失败:", error);
  } finally {
    manualReviewLoading.value = false;
  }
}

async function loadThresholds() {
  if (thresholds.value || thresholdLoading.value) return;
  thresholdLoading.value = true;
  try {
    const res = await axios.get("/novels/publish-readiness/thresholds");
    thresholds.value = res.data.data || res.data;
  } catch (error) {
    console.error("加载发布门槛失败:", error);
    showToast("发布门槛加载失败", "warning");
  } finally {
    thresholdLoading.value = false;
  }
}

async function saveCalibration() {
  if (!props.novelId || !readiness.value) return;
  calibrationSaving.value = true;
  calibrationSaved.value = false;
  try {
    const issue_tags = calibrationTagsText.value
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean);
    await axios.post(`/novels/${props.novelId}/publish-calibrations`, {
      manual_verdict: calibrationForm.value.manual_verdict,
      reviewer: calibrationForm.value.reviewer,
      notes: calibrationForm.value.notes,
      issue_tags,
    });
    calibrationSaved.value = true;
    await loadCalibrationReport();
    showToast("校准记录已保存", "success");
  } catch (error) {
    console.error("保存发布校准记录失败:", error);
    showToast("校准记录保存失败", "warning");
  } finally {
    calibrationSaving.value = false;
  }
}

function applyManualReviewPlan() {
  if (!manualReviewPlan.value) return;
  const plan = manualReviewPlan.value;
  calibrationForm.value.manual_verdict =
    plan.recommended_verdict || "needs_edit";
  calibrationTagsText.value = (plan.recommended_tags || []).join(", ");
  const chapters = (plan.sample_chapters || [])
    .map((chapter) => `#${chapter.chapter_number}`)
    .join("、");
  calibrationForm.value.notes = chapters
    ? `按抽样复核建议检查 ${chapters}，只记录结论，不粘贴正文。`
    : "按抽样复核建议检查，只记录结论，不粘贴正文。";
  showCalibration.value = true;
}

async function loadCalibrationReport() {
  if (!props.novelId) return;
  try {
    const res = await axios.get(
      `/novels/${props.novelId}/publish-calibration-report`,
    );
    calibrationReport.value = res.data.data || res.data;
  } catch (error) {
    console.error("加载发布校准报告失败:", error);
  }
}

watch(showThresholds, (value) => {
  if (value) loadThresholds();
});

watch(showCalibration, (value) => {
  if (value) loadCalibrationReport();
});

watch(
  () => props.novelId,
  () => {
    readiness.value = null;
    calibrationSaved.value = false;
    calibrationReport.value = null;
    manualReviewPlan.value = null;
    loadReadiness();
  },
);

onMounted(() => {
  loadReadiness();
});
</script>

<style scoped>
.publish-readiness {
  margin: 20px 0;
  padding: 22px;
}
.readiness-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.readiness-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}
.readiness-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}
.readiness-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.readiness-empty,
.readiness-error {
  padding: 22px;
  color: var(--ink-light);
  text-align: center;
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
}
.readiness-error {
  color: #ff7777;
  border-color: rgba(244, 67, 54, 0.45);
}

.readiness-overview {
  display: grid;
  grid-template-columns: 180px minmax(0, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}
.score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 150px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
.score-card.passed {
  border-color: rgba(76, 175, 80, 0.5);
}
.score-card.failed {
  border-color: rgba(244, 67, 54, 0.5);
}
.score-number {
  color: var(--gold-light);
  font-size: 42px;
  font-weight: 800;
  line-height: 1;
}
.score-label {
  color: var(--ink-light);
  font-size: 13px;
}
.status-badge {
  margin-top: 4px;
  padding: 3px 10px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.1);
  color: var(--paper-white);
  font-size: 12px;
}
.score-card.passed .status-badge {
  background: rgba(76, 175, 80, 0.22);
  color: #8fe28f;
}
.score-card.failed .status-badge {
  background: rgba(244, 67, 54, 0.2);
  color: #ff9b9b;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}
.summary-item {
  padding: 12px 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
.summary-label {
  display: block;
  color: var(--ink-light);
  font-size: 12px;
  margin-bottom: 6px;
}
.summary-item strong {
  display: block;
  color: var(--paper-white);
  font-size: 18px;
  margin-bottom: 4px;
}
.summary-item small {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.4;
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

.threshold-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}
.manual-review-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}
.manual-review-summary,
.recommended-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}
.manual-review-summary span,
.recommended-tags span {
  padding: 5px 9px;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.12);
  font-size: 12px;
}
.sample-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 10px;
}
.sample-row {
  display: grid;
  gap: 4px;
  min-height: 88px;
  padding: 10px 12px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}
.sample-row:hover {
  border-color: rgba(212, 168, 67, 0.55);
  background: rgba(212, 168, 67, 0.1);
}
.sample-row strong {
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.4;
}
.sample-row span,
.sample-row small {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.4;
}
.manual-checklist {
  display: grid;
  gap: 6px;
  margin-bottom: 10px;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.5;
}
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
.threshold-list {
  display: grid;
  gap: 8px;
}
.threshold-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 10px 12px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}
.threshold-row strong {
  color: var(--paper-white);
}
.threshold-row p {
  margin: 4px 0 0 0;
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.5;
}
.threshold-row span {
  color: var(--gold-light);
  font-size: 12px;
  white-space: nowrap;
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
.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}
.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .readiness-header,
  .readiness-overview,
  .threshold-row {
    grid-template-columns: 1fr;
  }
  .readiness-header {
    align-items: flex-start;
  }
  .readiness-actions {
    justify-content: flex-start;
  }
  .summary-grid {
    grid-template-columns: 1fr;
  }
  .calibration-grid {
    grid-template-columns: 1fr;
  }
  .sample-list {
    grid-template-columns: 1fr;
  }
}
</style>
