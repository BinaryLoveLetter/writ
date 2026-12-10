import { ref } from "vue";
import axios from "../utils/axios";
import {
  branchChoicesFromResponse,
  branchStatusFromResponse,
  choicePayload,
  foreshadowItemsFromResponse,
  tkgAddedFromResponse,
  tkgConflictsFromResponse,
  tkgExtractPayload,
  tkgStatsFromResponse,
} from "../utils/editorNarrativeTools";
import { showToast } from "../utils/toast";

export function useEditorNarrativeTools({ novelId, currentChapter }) {
  const foreshadows = ref([]);
  const foreshadowLoading = ref(false);
  const branchChoices = ref([]);
  const branchStatus = ref(null);
  const branchLoading = ref(false);
  const tkgStats = ref(null);
  const tkgConflicts = ref([]);
  const tkgLoading = ref(false);

  async function loadForeshadows() {
    if (!novelId.value) return;
    foreshadowLoading.value = true;
    try {
      const res = await axios.get(`/chapters/foreshadows/${novelId.value}`);
      foreshadows.value = foreshadowItemsFromResponse(res.data);
    } catch (e) {
      console.error("加载伏笔数据失败:", e);
      foreshadows.value = [];
      showToast("加载伏笔数据失败", "warning");
    } finally {
      foreshadowLoading.value = false;
    }
  }

  async function loadBranchStatus() {
    if (!novelId.value) return;
    branchLoading.value = true;
    try {
      const res = await axios.get(`/novels/${novelId.value}/branch-status`);
      branchStatus.value = branchStatusFromResponse(res.data);
    } catch (e) {
      console.error("加载分支状态失败:", e);
      branchStatus.value = null;
      showToast("加载分支状态失败", "warning");
    } finally {
      branchLoading.value = false;
    }
  }

  async function generateChoices() {
    if (!novelId.value || !currentChapter.value) {
      showToast("请先选择章节", "warning");
      return;
    }
    branchLoading.value = true;
    try {
      const chNum = currentChapter.value.chapter_number;
      const res = await axios.post(
        `/novels/${novelId.value}/generate-choices/${chNum}`,
      );
      branchChoices.value = branchChoicesFromResponse(res.data);
      showToast(`生成了${branchChoices.value.length}个分支选择`, "success");
    } catch (e) {
      console.error("分支生成失败:", e);
      showToast("分支生成失败", "error");
    } finally {
      branchLoading.value = false;
    }
  }

  async function applyChoice(choiceId) {
    if (!novelId.value || !currentChapter.value) return;
    try {
      const chNum = currentChapter.value.chapter_number;
      const res = await axios.post(
        `/novels/${novelId.value}/apply-choice/${chNum}`,
        choicePayload(choiceId),
      );
      if (res.data.success) {
        showToast("选择已应用", "success");
        branchChoices.value = [];
        await loadBranchStatus();
      }
    } catch (e) {
      console.error("选择应用失败:", e);
      showToast("选择应用失败", "error");
    }
  }

  async function loadTKGData() {
    if (!novelId.value) return;
    tkgLoading.value = true;
    try {
      const [statsRes, conflictsRes] = await Promise.all([
        axios.get(`/generator/tkg/statistics/${novelId.value}`),
        axios.get(`/generator/tkg/conflicts/${novelId.value}`),
      ]);
      tkgStats.value = tkgStatsFromResponse(statsRes.data);
      tkgConflicts.value = tkgConflictsFromResponse(conflictsRes.data);
    } catch (e) {
      console.error("加载TKG数据失败:", e);
      tkgStats.value = null;
      tkgConflicts.value = [];
      showToast("加载知识图谱失败", "warning");
    } finally {
      tkgLoading.value = false;
    }
  }

  async function extractTKG() {
    if (!novelId.value || !currentChapter.value) {
      showToast("请先选择章节", "warning");
      return;
    }
    tkgLoading.value = true;
    try {
      const chNum = currentChapter.value.chapter_number;
      const res = await axios.post(
        "/generator/tkg/extract",
        tkgExtractPayload(novelId.value, chNum),
      );
      if (res.data.success) {
        const added = tkgAddedFromResponse(res.data);
        showToast(`提取完成，新增${added}条关系`, "success");
        await loadTKGData();
      }
    } catch (e) {
      console.error("图谱提取失败:", e);
      showToast("图谱提取失败", "error");
    } finally {
      tkgLoading.value = false;
    }
  }

  return {
    foreshadows,
    foreshadowLoading,
    branchChoices,
    branchStatus,
    branchLoading,
    tkgStats,
    tkgConflicts,
    tkgLoading,
    loadForeshadows,
    loadBranchStatus,
    generateChoices,
    applyChoice,
    loadTKGData,
    extractTKG,
  };
}
