<template>
  <div v-if="watchResult" class="watch-result gothic-card">
    <div class="watch-result-header">
      <h4>📁 监听文件夹扫描结果</h4>
      <button class="btn-gothic btn-small close-button" @click="$emit('close')">
        关闭
      </button>
    </div>
    <p class="watch-message">{{ watchResult.message }}</p>
    <div class="watch-stats">
      <span class="imported">✅ 导入: {{ watchResult.imported }}</span>
      <span class="skipped">⏭️ 跳过: {{ watchResult.skipped }}</span>
      <span class="failed">❌ 失败: {{ watchResult.failed }}</span>
      <span v-if="watchResult.remaining > 0" class="remaining">
        📦 剩余: {{ watchResult.remaining }}
      </span>
    </div>

    <div v-if="hasTypeStats" class="watch-meta">
      <span class="meta-label">按类型：</span>
      <span
        v-for="(count, ext) in watchResult.type_stats"
        :key="ext"
        class="meta-value"
      >
        {{ ext }}: {{ count }}
      </span>
    </div>

    <div v-if="hasSkipReasons" class="watch-meta compact">
      <span class="meta-label">跳过原因：</span>
      <span
        v-for="(count, reason) in watchResult.skip_reasons"
        :key="reason"
        class="skip-value"
      >
        {{ reason }}: {{ count }}
      </span>
    </div>

    <div v-if="hasIgnored" class="watch-meta compact">
      <span class="meta-label">忽略的无效文件：</span>
      <span
        v-for="(count, ext) in watchResult.ignored"
        :key="ext"
        class="ignored-value"
      >
        {{ ext }}: {{ count }}
      </span>
    </div>

    <div v-if="watchResult.remaining > 0" class="continue-row">
      <button
        class="btn-gothic btn-small"
        :disabled="scanningWatch"
        @click="$emit('scan-watch-folder')"
      >
        {{ scanningWatch ? "⏳ 继续导入..." : "▶️ 继续导入剩余" }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  watchResult: {
    type: Object,
    default: null,
  },
  scanningWatch: {
    type: Boolean,
    default: false,
  },
});

defineEmits(["close", "scan-watch-folder"]);

const hasTypeStats = computed(
  () =>
    props.watchResult?.type_stats &&
    Object.keys(props.watchResult.type_stats).length,
);

const hasSkipReasons = computed(
  () =>
    props.watchResult?.skip_reasons &&
    Object.keys(props.watchResult.skip_reasons).length,
);

const hasIgnored = computed(
  () =>
    props.watchResult?.ignored && Object.keys(props.watchResult.ignored).length,
);
</script>

<style scoped>
.watch-result {
  margin-bottom: 16px;
}

.watch-result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.watch-result-header h4 {
  color: var(--gold-accent);
  margin: 0;
}

.close-button {
  padding: 2px 8px;
  font-size: 11px;
}

.watch-message {
  color: var(--ink-light);
  font-size: 12px;
  margin: 6px 0;
}

.watch-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.imported {
  color: var(--jade-light);
}

.skipped {
  color: var(--gold-accent);
}

.failed {
  color: var(--cinnabar-light);
}

.remaining,
.meta-label {
  color: var(--ink-light);
}

.watch-meta {
  margin-top: 8px;
}

.watch-meta.compact {
  margin-top: 4px;
}

.meta-label,
.meta-value,
.skip-value,
.ignored-value {
  font-size: 12px;
}

.meta-value {
  color: var(--paper-white);
  margin-left: 8px;
}

.skip-value {
  color: var(--gold-accent);
  margin-left: 8px;
}

.ignored-value {
  color: var(--ink-medium);
  margin-left: 8px;
}

.continue-row {
  margin-top: 8px;
}
</style>
