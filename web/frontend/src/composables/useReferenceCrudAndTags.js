/* eslint-disable no-console */
import { ref } from "vue";
import axios from "../utils/axios";
import { successfulMaintenanceResponseData } from "../utils/referenceMaintenance";
import { showToast } from "../utils/toast";

export function useReferenceCrudAndTags(referenceStore, options = {}) {
  const analyzingRefId = ref(null);
  const showTagDialog = ref(false);
  const tagEditRef = ref(null);
  const tagEditField = ref("tags");
  const tagEditValue = ref("");
  const newRef = ref({
    title: "",
    author: "",
    plot_types: "",
    tags: "",
    summary: "",
  });

  function resetForm() {
    newRef.value = {
      title: "",
      author: "",
      plot_types: "",
      tags: "",
      summary: "",
    };
  }

  function updateNewReferenceField(field, value) {
    newRef.value[field] = value;
  }

  async function addReference() {
    if (!newRef.value.title) {
      showToast("请输入标题", "warning");
      return;
    }

    try {
      await referenceStore.addReference(newRef.value);
      options.closeAddDialog?.();
      resetForm();
      showToast("参考添加成功！", "success");
    } catch (error) {
      console.error("添加失败:", error);
      showToast("添加失败", "error");
    }
  }

  async function deleteReference(refId) {
    const confirmed = await options.confirm?.("确定要删除此参考作品吗？", {
      title: "删除参考",
      type: "danger",
    });
    if (!confirmed) return;

    try {
      await referenceStore.deleteReference(refId);
      showToast("已删除", "success");
    } catch {
      showToast("删除失败", "error");
    }
  }

  function isDeepAnalyzed(ref) {
    if (!ref.style_notes) return false;
    try {
      const parsed = JSON.parse(ref.style_notes);
      return !!(parsed.language_style || parsed.rhythm || parsed.plot_patterns);
    } catch {
      return false;
    }
  }

  async function deepAnalyze(ref) {
    analyzingRefId.value = ref.id;
    try {
      const response = await axios.post(`/references/deep-analyze/${ref.id}`);
      const data = successfulMaintenanceResponseData(response.data);
      if (data) {
        showToast(data.message, "success");
        ref.style_notes = JSON.stringify(data.analysis);
        ref.analysis_status = "completed";
      }
    } catch (error) {
      console.error("深度分析失败:", error);
      showToast(
        "深度分析失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
      ref.analysis_status = "failed";
    } finally {
      analyzingRefId.value = null;
    }
  }

  function editTags(ref, field) {
    tagEditRef.value = ref;
    tagEditField.value = field;
    tagEditValue.value = ref[field] || "";
    showTagDialog.value = true;
  }

  async function saveTags() {
    if (!tagEditRef.value) return;
    try {
      await axios.put(`/references/${tagEditRef.value.id}/tags`, {
        [tagEditField.value]: tagEditValue.value,
      });
      tagEditRef.value[tagEditField.value] = tagEditValue.value;
      showTagDialog.value = false;
      showToast("标签已更新", "success");
    } catch (error) {
      showToast(
        "更新失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  }

  return {
    analyzingRefId,
    showTagDialog,
    tagEditRef,
    tagEditField,
    tagEditValue,
    newRef,
    updateNewReferenceField,
    addReference,
    deleteReference,
    isDeepAnalyzed,
    deepAnalyze,
    editTags,
    saveTags,
  };
}
