import { defineStore } from "pinia";
import { computed, ref } from "vue";
import axios from "../utils/axios";
import { authStatusFromResponse } from "../utils/authStoreData";

export const useAuthStore = defineStore("auth", () => {
  const status = ref({
    auth_required: true,
    authenticated: false,
    is_admin: false,
  });
  const loaded = ref(false);

  const isAdmin = computed(() => !!status.value?.is_admin);

  async function fetchStatus() {
    try {
      const res = await axios.get("/auth/status", { silent: true });
      status.value = authStatusFromResponse(res.data, status.value);
    } finally {
      loaded.value = true;
    }
    return status.value;
  }

  return {
    status,
    loaded,
    isAdmin,
    fetchStatus,
  };
});
