import { ref } from "vue";
import axios from "../utils/axios";
import {
  aiProbabilityPercent,
  findChapterByNumber,
  qualityNestedResult,
  qualityResponseData,
  qualityResponseList,
} from "../utils/editorQualityTools";
import { showToast } from "../utils/toast";

export function useEditorQualityTools({
  novelId,
  currentChapter,
  content,
  aiLoading,
  aiTab,
  confirm,
}) {
  const antiSlopResult = ref(null);
  const ruleAuditResult = ref(null);
  const aiDetectResult = ref(null);
  const aiRewriting = ref(false);
  const aiRewriteResult = ref(null);

  function requireChapter() {
    if (!novelId.value || !currentChapter.value) {
      showToast("请先选择章节", "warning");
      return null;
    }
    return currentChapter.value.chapter_number;
  }

  async function antiSlopCheck() {
    const chNum = requireChapter();
    if (!chNum) return;
    aiLoading.value = true;
    try {
      const res = await axios.post(
        `/novels/${novelId.value}/anti-slop/${chNum}`,
      );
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
    const chNum = requireChapter();
    if (!chNum) return;
    aiLoading.value = true;
    try {
      const res = await axios.post(
        `/novels/${novelId.value}/rule-audit/${chNum}`,
      );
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
    const chNum = requireChapter();
    if (!chNum) return;
    aiLoading.value = true;
    aiDetectResult.value = null;
    aiRewriteResult.value = null;
    try {
      const res = await axios.get(
        `/detection/chapter/${novelId.value}/${chNum}`,
      );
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
    const chNum = requireChapter();
    if (!chNum) return;
    const ok = await confirm("反检测改写将修改当前章节内容，确定继续吗？", {
      title: "反检测改写",
      type: "warning",
    });
    if (!ok) return;
    aiRewriting.value = true;
    aiRewriteResult.value = null;
    try {
      const res = await axios.post(
        `/detection/chapter/${novelId.value}/${chNum}/rewrite?target_ai_prob=0.3`,
      );
      const rewriteData = qualityResponseData(res.data);
      aiRewriteResult.value = rewriteData;
      if (rewriteData.was_rewritten) {
        showToast("反检测改写完成，内容已更新", "success");
        const chRes = await axios.get("/chapters/", {
          params: { novel_id: novelId.value },
        });
        const chapters = qualityResponseList(chRes.data);
        const updated = findChapterByNumber(chapters, chNum);
        if (updated) {
          content.value = updated.content || content.value;
        }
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
