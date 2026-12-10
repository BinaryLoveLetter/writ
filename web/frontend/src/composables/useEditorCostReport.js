import { ref } from "vue";
import axios from "../utils/axios";
import { costReportFromResponse } from "../utils/editorResponseData";
import { showToast } from "../utils/toast";

export function useEditorCostReport() {
  const costReport = ref(null);

  async function loadCostReport() {
    if (costReport.value) {
      costReport.value = null;
      return;
    }
    try {
      const res = await axios.get("/novels/cost-report");
      costReport.value = costReportFromResponse(res.data);
    } catch (e) {
      console.error("加载成本报告失败:", e);
      costReport.value = null;
      showToast("加载成本报告失败", "warning");
    }
  }

  return {
    costReport,
    loadCostReport,
  };
}
