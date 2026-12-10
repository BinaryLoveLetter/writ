import { ref } from "vue";
import axios from "../utils/axios";
import {
  aiProbabilityPercent,
  qualityNestedResult,
  qualityResponseData,
} from "../utils/editorQualityTools";
import { showToast } from "../utils/toast";
import { useEditorContextGuard } from "./useEditorContextGuard";

export function useEditorQualityTools({
  novelId,
  currentChapterId,
  currentChapter,
  chapterTitle,
  content,
  aiResult = ref(""),
  aiResultMeta = ref(null),
  aiLoading,
  aiTab,
  editorContext: sharedEditorContext,
}) {
  const antiSlopResult = ref(null);
  const ruleAuditResult = ref(null);
  const aiDetectResult = ref(null);
  const aiRewriting = ref(false);
  const aiRewriteResult = ref(null);
  const editorContext =
    sharedEditorContext ||
    useEditorContextGuard({
      novelId,
      currentChapterId,
      currentChapter,
      chapterTitle,
      content,
    });

  function requireChapter() {
    if (!novelId.value || !currentChapter.value) {
      showToast("请先选择章节", "warning");
      return null;
    }
    return currentChapter.value.chapter_number;
  }

  async function antiSlopCheck() {
    if (aiLoading.value || aiRewriting.value) return;
    const chNum = requireChapter();
    if (!chNum) return;
    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post(
        `/novels/${requestContext.novelId}/anti-slop/${chNum}`,
      );
      if (!editorContext.isCurrent(requestContext)) return;
      antiSlopResult.value = qualityNestedResult(res.data);
      aiTab.value = "quality";
      showToast(
        `AI痕迹检测完成，扣分${antiSlopResult.value?.slop_score || 0}`,
        "success",
      );
    } catch {
      showToast("AI痕迹检测失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function ruleAuditCheck() {
    if (aiLoading.value || aiRewriting.value) return;
    const chNum = requireChapter();
    if (!chNum) return;
    const requestContext = editorContext.capture();
    aiLoading.value = true;
    try {
      const res = await axios.post(
        `/novels/${requestContext.novelId}/rule-audit/${chNum}`,
      );
      if (!editorContext.isCurrent(requestContext)) return;
      ruleAuditResult.value = qualityNestedResult(res.data);
      aiTab.value = "quality";
      const critical = (ruleAuditResult.value?.issues || []).filter(
        (i) => i.severity === "critical",
      ).length;
      showToast(
        `规则审查完成，${critical}个严重问题`,
        critical > 0 ? "warning" : "success",
      );
    } catch {
      showToast("规则审查失败", "error");
    } finally {
      aiLoading.value = false;
    }
  }

  async function aiDetectChapter() {
    if (aiLoading.value || aiRewriting.value) return;
    const chNum = requireChapter();
    if (!chNum) return;
    const requestContext = editorContext.capture();
    aiLoading.value = true;
    aiDetectResult.value = null;
    aiRewriteResult.value = null;
    try {
      const res = await axios.get(
        `/detection/chapter/${requestContext.novelId}/${chNum}`,
      );
      if (!editorContext.isCurrent(requestContext)) return;
      const detectData = qualityResponseData(res.data);
      aiDetectResult.value = detectData;
      aiTab.value = "quality";
      const prob = aiProbabilityPercent(detectData);
      showToast(
        `AI检测完成，AI概率 ${prob}%`,
        detectData.is_ai ? "warning" : "success",
      );
    } catch (error) {
      showToast(
        "AI检测失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      aiLoading.value = false;
    }
  }

  async function aiRewriteChapter() {
    if (aiLoading.value || aiRewriting.value) return;
    const chNum = requireChapter();
    if (!chNum) return;
    if (!content.value.trim()) {
      showToast("请先输入需要改写的正文", "warning");
      return;
    }
    const requestContext = editorContext.capture();
    aiLoading.value = true;
    aiRewriting.value = true;
    aiRewriteResult.value = null;
    try {
      const res = await axios.post("/detection/rewrite", {
        content: requestContext.content,
        target_ai_prob: 0.3,
        novel_id: requestContext.novelId,
      });
      if (!editorContext.isCurrent(requestContext)) return;
      const rewriteData = qualityResponseData(res.data);
      aiRewriteResult.value = rewriteData;
      if (rewriteData.was_rewritten) {
        if (!rewriteData.rewritten_content) {
          showToast("未收到改写候选稿，原文未修改，请重试", "error");
          return;
        }
        editorContext.publishCandidate(
          aiResult,
          aiResultMeta,
          rewriteData.rewritten_content,
          requestContext,
          "反检测改写",
        );
        showToast("改写候选稿已生成，尚未替换或保存正文", "success");
      } else {
        showToast("无需改写，当前文本AI概率已足够低", "info");
      }
    } catch (error) {
      showToast(
        "反检测改写失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    } finally {
      aiRewriting.value = false;
      aiLoading.value = false;
    }
  }

  return {
    antiSlopResult,
    ruleAuditResult,
    aiDetectResult,
    aiRewriting,
    aiRewriteResult,
    antiSlopCheck,
    ruleAuditCheck,
    aiDetectChapter,
    aiRewriteChapter,
  };
}
