<template>
  <section class="publish-readiness gothic-card" aria-label="发布就绪检查">
    <PublishReadinessHeader
      :loading="loading"
      :show-calibration="showCalibration"
      :show-thresholds="showThresholds"
      @refresh="loadReadiness"
      @toggle-calibration="showCalibration = !showCalibration"
      @toggle-thresholds="showThresholds = !showThresholds"
    />

    <div v-if="loading && !readiness" class="readiness-empty">
      正在加载发布就绪数据...
    </div>
    <div v-else-if="errorMessage" class="readiness-error">
      {{ errorMessage }}
    </div>

    <template v-if="readiness">
      <ReadinessOverview :readiness="readiness" :summary="summary" />
      <ReadinessIssueList
        :issues="issues"
        @open-chapter-number="$emit('open-chapter-number', $event)"
      />
    </template>

    <ManualReviewPlan
      v-if="manualReviewPlan"
      :plan="manualReviewPlan"
      @apply="applyManualReviewPlan"
      @open-chapter-number="$emit('open-chapter-number', $event)"
    />

    <ThresholdGuide
      v-if="showThresholds"
      :thresholds="thresholds"
      :items="thresholdItems"
      :loading="thresholdLoading"
    />

    <CalibrationPanel
      v-if="showCalibration"
      v-model:manual-verdict="calibrationForm.manual_verdict"
      v-model:reviewer="calibrationForm.reviewer"
      v-model:tags-text="calibrationTagsText"
      v-model:notes="calibrationForm.notes"
      :saving="calibrationSaving"
      :saved="calibrationSaved"
      :can-save="Boolean(readiness)"
      :report="calibrationReport"
      @save="saveCalibration"
    />
  </section>
</template>

<script setup>
/* eslint-disable no-console */
import { computed, onMounted, ref, watch } from "vue";
import CalibrationPanel from "./publish-readiness/CalibrationPanel.vue";
import ManualReviewPlan from "./publish-readiness/ManualReviewPlan.vue";
import PublishReadinessHeader from "./publish-readiness/PublishReadinessHeader.vue";
import ReadinessIssueList from "./publish-readiness/ReadinessIssueList.vue";
import ReadinessOverview from "./publish-readiness/ReadinessOverview.vue";
import ThresholdGuide from "./publish-readiness/ThresholdGuide.vue";
import axios from "../utils/axios";
import {
  calibrationPayload,
  publishReadinessResponseData,
} from "../utils/publishReadinessView";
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
const thresholdItems = computed(() => [
  ...(thresholds.value?.thresholds || []),
  ...(thresholds.value?.fixed_checks || []),
]);

async function loadReadiness() {
  if (!props.novelId) return;
  loading.value = true;
  errorMessage.value = "";
  try {
    const res = await axios.get(`/novels/${props.novelId}/publish-readiness`);
    readiness.value = publishReadinessResponseData(res.data);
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
    manualReviewPlan.value = publishReadinessResponseData(res.data);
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
    thresholds.value = publishReadinessResponseData(res.data);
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
    await axios.post(
      `/novels/${props.novelId}/publish-calibrations`,
      calibrationPayload(calibrationForm.value, calibrationTagsText.value),
    );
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
    calibrationReport.value = publishReadinessResponseData(res.data);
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
</style>
