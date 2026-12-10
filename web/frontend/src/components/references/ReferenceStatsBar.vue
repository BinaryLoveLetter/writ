<template>
  <div v-if="refStats" class="reference-stats gothic-card">
    <span class="stat-total">📚 总计: {{ refStats.total }} 部</span>
    <span class="stat-analyzed">🔬 已分析: {{ refStats.analyzed }} 部</span>
    <span class="stat-words">
      📝 总字数: {{ totalWordsInTenThousands }} 万字
    </span>
    <span v-if="storageStats" class="stat-muted">
      💾 存储占用: {{ storageSizeMb }} MB
    </span>
    <span v-if="watchFolderPath" class="stat-muted">
      📁 监听: {{ watchFolderPath }}
    </span>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  refStats: {
    type: Object,
    default: null,
  },
  storageStats: {
    type: Object,
    default: null,
  },
  watchFolderPath: {
    type: String,
    default: "",
  },
});

const totalWordsInTenThousands = computed(() =>
  ((props.refStats?.total_words || 0) / 10000).toFixed(0),
);

const storageSizeMb = computed(() =>
  (props.storageStats?.total_size_mb || 0).toFixed(0),
);
</script>

<style scoped>
.reference-stats {
  margin-bottom: 16px;
  padding: 12px 16px;
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
  font-size: 13px;
}

.stat-total {
  color: var(--jade-light);
}

.stat-analyzed {
  color: var(--gold-accent);
}

.stat-words,
.stat-muted {
  color: var(--ink-light);
}
</style>
