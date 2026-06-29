<template>
  <div class="search-bar gothic-card">
    <input
      :value="searchQuery"
      class="input-gothic search-input"
      placeholder="🔍 搜索关键词，如：霸道总裁、复仇、穿越..."
      @input="$emit('update:search-query', $event.target.value)"
    />

    <div v-if="searchQuery.trim()" class="semantic-row">
      <button
        class="btn-gothic btn-small semantic-button"
        :disabled="semanticSearching"
        @click="$emit('semantic-search')"
      >
        {{ semanticSearching ? "⏳ 语义搜索中..." : "🧠 语义搜索" }}
      </button>
    </div>

    <div class="vector-row">
      <button
        class="btn-gothic btn-small build-button"
        :disabled="buildingIndex"
        @click="$emit('build-vector-index')"
      >
        {{ buildingIndex ? "⏳ 构建索引中..." : "🔮 构建向量索引" }}
      </button>
      <button
        v-if="vectorIndexStats"
        class="btn-gothic btn-small stats-button"
        @click="$emit('load-vector-index-stats')"
      >
        📊 索引状态
      </button>
      <span v-if="vectorIndexStats" class="index-status">
        📋 {{ vectorIndexStats.total_vectors || 0 }} 条向量 | 模型:
        {{ vectorIndexStats.model || "BGE-M3" }}
      </span>
      <button
        class="btn-gothic btn-small diagnostics-button"
        @click="$emit('toggle-diagnostics')"
      >
        {{ showDiagnostics ? "🔼 收起诊断" : "🔬 检索诊断" }}
      </button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  searchQuery: {
    type: String,
    default: "",
  },
  semanticSearching: {
    type: Boolean,
    default: false,
  },
  buildingIndex: {
    type: Boolean,
    default: false,
  },
  vectorIndexStats: {
    type: Object,
    default: null,
  },
  showDiagnostics: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "update:search-query",
  "semantic-search",
  "build-vector-index",
  "load-vector-index-stats",
  "toggle-diagnostics",
]);
</script>

<style scoped>
.search-bar {
  margin: 20px 0;
}

.search-input {
  width: 100%;
}

.semantic-row {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

.vector-row {
  margin-top: 8px;
  display: flex;
  gap: 8px;
  align-items: center;
}

.semantic-button {
  border-color: #9c27b0;
  font-size: 11px;
}

.build-button {
  border-color: #e91e63;
  font-size: 11px;
}

.stats-button {
  border-color: #795548;
  font-size: 11px;
}

.diagnostics-button {
  border-color: #00bcd4;
  font-size: 11px;
}

.index-status {
  font-size: 11px;
  color: var(--ink-light);
}
</style>
