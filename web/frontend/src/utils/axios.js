import axios from "axios";
import { useToastStore } from "../stores/toast.js";

const apiClient = axios.create({
  baseURL: "/api",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

const AUTH_TOKEN_STORAGE_KEY = "auth_token";
let authPromptOpen = false;

function getStoredAuthToken() {
  try {
    return localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || "";
  } catch {
    return "";
  }
}

function saveAuthToken(token) {
  try {
    localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token);
  } catch {
    // Ignore storage failures; the retry below will still use the in-memory token.
  }
}

function requestAuthToken(message = "Enter access token") {
  if (authPromptOpen) {
    return getStoredAuthToken();
  }
  authPromptOpen = true;
  const token = window.prompt(message);
  authPromptOpen = false;
  if (!token || !token.trim()) {
    return "";
  }
  const authToken = token.trim();
  saveAuthToken(authToken);
  return authToken;
}

let activeRequests = 0;

function startLoading() {
  activeRequests++;
  if (activeRequests === 1) {
    window.dispatchEvent(new CustomEvent("loading-change", { detail: true }));
  }
}

function stopLoading() {
  activeRequests = Math.max(0, activeRequests - 1);
  if (activeRequests === 0) {
    window.dispatchEvent(new CustomEvent("loading-change", { detail: false }));
  }
}

function notifyUser(message, type = "error") {
  try {
    useToastStore().show(message, type);
  } catch {
    console.error(`[API ${type}]: ${message}`);
  }
}

let _globalErrorSuppressed = false;

export function suppressGlobalErrors() {
  _globalErrorSuppressed = true;
}

export function restoreGlobalErrors() {
  _globalErrorSuppressed = false;
}

apiClient.interceptors.request.use(
  (config) => {
    let authToken = getStoredAuthToken();
    if (!authToken && config.requireAuth !== false) {
      authToken = requestAuthToken();
    }
    if (authToken) {
      config.headers = config.headers || {};
      if (!config.headers.Authorization) {
        config.headers.Authorization = `Bearer ${authToken}`;
      }
    }
    if (config.silent !== true) startLoading();
    return config;
  },
  (error) => {
    stopLoading();
    return Promise.reject(error);
  },
);

apiClient.interceptors.response.use(
  (response) => {
    stopLoading();
    return response;
  },
  (error) => {
    stopLoading();
    const config = error.config || {};
    if (config.silent || _globalErrorSuppressed) {
      return Promise.reject(error);
    }

    if (error.response) {
      const status = error.response.status;
      if (status === 401 && !config._authRetry) {
        const authToken = requestAuthToken("Access token expired or invalid. Enter access token");
        if (authToken) {
          config._authRetry = true;
          config.headers = config.headers || {};
          config.headers.Authorization = `Bearer ${authToken}`;
          return apiClient(config);
        }
      }
      if (status === 400 || status === 404) {
        return Promise.reject(error);
      }
      const detail = error.response.data?.detail || "";
      const messages = {
        401: "未授权，请重新登录",
        403: "禁止访问",
        500: "服务器内部错误，请稍后重试",
        502: "网关错误，服务可能正在重启",
        503: "服务暂时不可用",
      };
      const msg =
        messages[status] ||
        (detail ? `请求失败: ${detail}` : `请求失败 (${status})`);
      notifyUser(msg);
    } else if (error.request) {
      notifyUser("网络连接失败，请检查网络", "warning");
    }
    return Promise.reject(error);
  },
);

export default apiClient;
