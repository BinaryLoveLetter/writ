﻿<template>
  <section class="vector-diagnostics gothic-card" aria-label="语义检索诊断">
    <div class="diagnostics-header">
      <div>
        <h3 class="cinnabar-text">🔮 语义检索诊断</h3>
        <p>向量索引状态、依赖检查、降级原因和修复建议</p>
      </div>
      <div class="diagnostics-actions">
        <button
          class="btn-gothic btn-small"
          :disabled="loading"
          aria-label="刷新诊断"
          @click="loadDiagnostics"
        >
          {{ loading ? "加载中..." : "🔄 刷新" }}
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="checkingModel"
          style="border-color: #9c27b0"
          aria-label="运行时诊断"
          @click="runModelCheck"
        >
          {{ checkingModel ? "⏳ 模型检测中..." : "🧠 运行诊断" }}
        </button>
        <button
          class="btn-gothic btn-small"
          style="border-color: #e91e63"
          aria-label="构建向量索引"
          @click="$emit('build-index')"
        >
          🔮 构建索引
        </button>
      </div>
    </div>

    <div v-if="loading && !diagnostics" class="diagnostics-empty">
      正在加载诊断数据...
    </div>
    <div
      v-else-if="checkingModel && diagnostics"
      class="diagnostics-empty"
      style="color: #9c27b0"
    >
      ⏳ 正在运行模型诊断，可能需要数十秒...
    </div>
    <div v-else-if="errorMessage" class="diagnostics-error">
      {{ errorMessage }}
    </div>

    <template v-if="diagnostics">
      <VectorOverview :diagnostics="diagnostics" />

      <DependencyStatusList :dependencies="diagnostics.dependencies || []" />

      <FixSuggestionList :suggestions="diagnostics.fix_suggestions || []" />

      <div
        v-if="
          !diagnostics.fix_suggestions ||
          diagnostics.fix_suggestions.length === 0
        "
        class="diagnostics-all-clear"
      >
        ✅ 未发现任何问题，语义检索运行正常。
      </div>
    </template>
  </section>
</template>

<script setup>
import { ref, onMounted } from "vue";
import DependencyStatusList from "./vector-diagnostics/DependencyStatusList.vue";
import FixSuggestionList from "./vector-diagnostics/FixSuggestionList.vue";
import VectorOverview from "./vector-diagnostics/VectorOverview.vue";
import axios from "@/utils/axios";
import { vectorDiagnosticsFromResponse } from "@/utils/vectorDiagnosticsView";

defineEmits(["build-index"]);

const loading = ref(false);
const checkingModel = ref(false);
const diagnostics = ref(null);
const errorMessage = ref("");

async function loadDiagnostics(checkModel = false) {
  loading.value = true;
  errorMessage.value = "";
  try {
    const { data } = await axios.get("/references/vector-diagnostics", {
      params: { check_model: checkModel },
    });
    diagnostics.value = vectorDiagnosticsFromResponse(data, diagnostics.value);
  } catch (err) {
    errorMessage.value =
      "加载诊断失败: " + (err.response?.data?.detail || "未知错误");
  } finally {
    loading.value = false;
  }
}

async function runModelCheck() {
  checkingModel.value = true;
  errorMessage.value = "";
  try {
    await loadDiagnostics(true);
  } finally {
    checkingModel.value = false;
  }
}

onMounted(() => {
  loadDiagnostics();
});
</script>

<style scoped>
.vector-diagnostics {
  margin-bottom: 20px;
}

.diagnostics-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
}

.diagnostics-header h3 {
  margin: 0 0 4px 0;
}

.diagnostics-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-actions {
  display: flex;
  gap: 6px;
}

.diagnostics-empty {
  padding: 24px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.diagnostics-error {
  padding: 12px;
  color: var(--cinnabar-light);
  background: rgba(201, 64, 50, 0.1);
  border: 1px solid var(--cinnabar-light);
  border-radius: 4px;
  margin-bottom: 12px;
  font-size: 13px;
}

.diagnostics-all-clear {
  padding: 16px;
  text-align: center;
  color: var(--jade-light);
  font-size: 13px;
  background: rgba(71, 161, 111, 0.08);
  border-radius: 4px;
}
</style>
