import { useToastStore } from "../stores/toast";

export function showToast(message, type = "info", duration = 3000) {
  try {
    const toastStore = useToastStore();
    toastStore.show(message, type, duration);
  } catch {
    console.warn("[Toast] Pinia store 未初始化，使用 console 输出:", message);
  }
}
