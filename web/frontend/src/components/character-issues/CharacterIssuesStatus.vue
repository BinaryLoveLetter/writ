<template>
  <div v-if="loading" class="issues-loading">扫描中，请稍候...</div>
  <div v-else-if="error" class="issues-error">{{ error }}</div>
  <div v-else-if="!scanned" class="issues-empty">
    点击"扫描问题"检测全部章节的人物一致性
  </div>
  <div v-else-if="!chapterCount" class="issues-empty">
    ✅ 未发现人物一致性问题
  </div>
</template>

<script setup>
defineProps({
  chapterCount: { type: Number, default: 0 },
  error: { type: String, default: "" },
  loading: { type: Boolean, default: false },
  scanned: { type: Boolean, default: false },
});
</script>

<style scoped>
.issues-loading,
.issues-error,
.issues-empty {
  color: #999;
  padding: 1rem;
  text-align: center;
  font-size: 0.9rem;
}

.issues-error {
  color: #ff6b6b;
}
</style>
