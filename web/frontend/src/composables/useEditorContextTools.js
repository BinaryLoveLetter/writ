/* eslint-disable no-console */
import { ref } from "vue";
import axios from "../utils/axios";
import { contextPreviewFromResponse } from "../utils/editorContextTools";
import { settledQualityResponseData } from "../utils/editorQualityTools";
import { showToast } from "../utils/toast";

export function useEditorContextTools({ novelId, currentChapter }) {
  const contextPreview = ref(null);
  const contextLoading = ref(false);
  const expandedSections = ref({});
  const qualityReport = ref(null);
  const qualityLoading = ref(false);

  async function loadContextPreview() {
    if (!novelId.value) return;
    contextLoading.value = true;
    try {
      const res = await axios.get(`/novels/${novelId.value}/context-preview`);
      contextPreview.value = contextPreviewFromResponse(res.data);
    } catch (e) {
      console.error("加载上下文预览失败:", e);
      showToast("加载上下文预览失败", "warning");
      contextPreview.value = null;
    } finally {
      contextLoading.value = false;
    }
  }

  async function loadQualityReport() {
    if (!novelId.value || !currentChapter.value) return;
    try {
      const chNum = currentChapter.value.chapter_number;
      const [slopRes, auditRes] = await Promise.allSettled([
        axios.post(`/novels/${novelId.value}/anti-slop/${chNum}`),
        axios.post(`/novels/${novelId.value}/rule-audit/${chNum}`),
      ]);
      const slopData = settledQualityResponseData(slopRes);
      const auditData = settledQualityResponseData(auditRes);

      const slopScore = slopData?.slop_score ?? 0;
      const auditIssues = auditData?.issues ?? [];
      const overallScore = Math.max(
        0,
        Math.round(100 - slopScore * 10 - auditIssues.length * 3),
      );

      qualityReport.value = {
        ai_score: Math.round(slopScore * 10),
        coherence_score: Math.max(
          0,
          100 -
            auditIssues.filter((i) => (i.type || i) === "coherence").length *
              15,
        ),
        consistency_score: Math.max(
          0,
          100 -
            auditIssues.filter((i) => (i.type || i) === "consistency").length *
              15,
        ),
        overall_score: overallScore,
        slop: slopData,
        audit: auditData,
        issues: auditIssues.map((i) =>
          typeof i === "string"
            ? i
            : i.message || i.description || JSON.stringify(i),
        ),
        readability: null,
      };
    } catch {
      showToast("加载质量报告失败", "warning");
    }
  }

  function toggleContextSection(key) {
    expandedSections.value[key] = !expandedSections.value[key];
  }

  return {
    contextPreview,
    contextLoading,
    expandedSections,
    qualityReport,
    qualityLoading,
    loadContextPreview,
    loadQualityReport,
    toggleContextSection,
  };
}
