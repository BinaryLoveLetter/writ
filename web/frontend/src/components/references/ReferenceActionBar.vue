<template>
  <div class="reference-actions">
    <button class="btn-gothic btn-small" @click="$emit('load-popular')">
      🔥 热门参考
    </button>
    <button class="btn-gothic btn-small" @click="$emit('add-reference')">
      ➕ 添加参考
    </button>
    <button class="btn-gothic btn-small import-button" @click="$emit('import')">
      📂 批量导入
    </button>
    <button class="btn-gothic btn-small upload-button" @click="$emit('upload')">
      📄 上传TXT
    </button>
    <button
      class="btn-gothic btn-small classify-button"
      :disabled="classifying"
      @click="$emit('batch-classify')"
    >
      {{ classifying ? "⏳ 分类中..." : "🏷️ 批量分类" }}
    </button>
    <button
      class="btn-gothic btn-small duplicate-button"
      :disabled="scanningDupes"
      @click="$emit('scan-duplicates')"
    >
      {{ scanningDupes ? "⏳ 扫描中..." : "🔍 查重扫描" }}
    </button>
    <button
      class="btn-gothic btn-small watch-button"
      :disabled="scanningWatch"
      @click="$emit('scan-watch-folder')"
    >
      {{ scanningWatch ? "⏳ 扫描中..." : "📁 扫描监听文件夹" }}
    </button>
    <button
      class="btn-gothic btn-small storage-button"
      @click="$emit('open-storage')"
    >
      💾 存储管理
    </button>
    <select
      v-if="genreOptions.length"
      :value="selectedGenre"
      class="input-gothic genre-select"
      @change="$emit('update:selected-genre', $event.target.value)"
    >
      <option value="">🏷️ 按题材筛选</option>
      <option v-for="genre in genreOptions" :key="genre" :value="genre">
        {{ genre }}
      </option>
    </select>
    <input
      ref="fileInput"
      type="file"
      multiple
      accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
      class="hidden-file-input"
      @change="$emit('file-upload', $event)"
    />
    <span v-if="importing" class="import-status">⏳ 导入中...</span>
  </div>
</template>

<script setup>
import { ref } from "vue";

defineProps({
  classifying: {
    type: Boolean,
    default: false,
  },
  scanningDupes: {
    type: Boolean,
    default: false,
  },
  scanningWatch: {
    type: Boolean,
    default: false,
  },
  genreOptions: {
    type: Array,
    default: () => [],
  },
  selectedGenre: {
    type: String,
    default: "",
  },
  importing: {
    type: Boolean,
    default: false,
  },
});

defineEmits([
  "load-popular",
  "add-reference",
  "import",
  "upload",
  "batch-classify",
  "scan-duplicates",
  "scan-watch-folder",
  "open-storage",
  "update:selected-genre",
  "file-upload",
]);

const fileInput = ref(null);

defineExpose({
  fileInput,
});
</script>

<style scoped>
.reference-actions {
  margin-bottom: 20px;
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.import-button {
  border-color: #4caf50;
}

.upload-button {
  border-color: #2196f3;
}

.classify-button {
  border-color: #00bcd4;
}

.duplicate-button {
  border-color: #ff9800;
}

.watch-button {
  border-color: #9c27b0;
}

.storage-button {
  border-color: #607d8b;
}

.genre-select {
  width: auto;
  padding: 4px 8px;
  font-size: 12px;
}

.hidden-file-input {
  display: none;
}
</style>
