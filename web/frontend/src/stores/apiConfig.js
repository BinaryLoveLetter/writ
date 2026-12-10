import { defineStore } from "pinia";
import { ref } from "vue";
import axios from "../utils/axios";
import {
  customApiSuccessResultFromResponse,
  providersFromResponse,
} from "../utils/customApiConfig";

export const useApiConfigStore = defineStore("apiConfig", () => {
  const providers = ref([]);
  const loading = ref(false);

  async function fetchProviders() {
    loading.value = true;
    try {
      const res = await axios.get("/config/providers");
      providers.value = providersFromResponse(res.data);
    } finally {
      loading.value = false;
    }
  }

  async function testConnection(data) {
    try {
      const res = await axios.post("/custom-api/test-connection", data);
      return customApiSuccessResultFromResponse(res.data, true);
    } catch (error) {
      const detail = error.response?.data?.detail;
      if (detail && typeof detail === "object") {
        return {
          success: false,
          message: detail.message,
          provider: detail.provider,
        };
      }
      return {
        success: false,
        message: error.response?.data?.detail || "连接测试失败",
      };
    }
  }

  async function saveConfig(data) {
    const res = await axios.post("/custom-api/save-config", data);
    return customApiSuccessResultFromResponse(res.data, res.data.success);
  }

  return { providers, loading, fetchProviders, testConnection, saveConfig };
});
