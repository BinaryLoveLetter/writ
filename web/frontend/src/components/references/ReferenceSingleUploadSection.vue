<template>
  <div class="import-section">
    <p class="import-hint">
      上传单个文件，系统将返回详细的分析结果（风格特征、章节预览等）。支持
      txt/epub/pdf/mobi/azw3/html 格式。
    </p>
    <div
      class="upload-area"
      @click="singleFileInput?.click()"
      @dragover.prevent
      @drop.prevent="$emit('single-drop', $event)"
    >
      <input
        ref="singleFileInput"
        type="file"
        accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
        class="hidden-file-input"
        @change="$emit('single-upload', $event)"
      />
      <p class="upload-icon">📑</p>
      <p>点击选择单个文件</p>
      <p class="upload-hint">单文件上传将返回更详细的分析结果</p>
    </div>
    <div v-if="singleUploadResult" class="upload-results">
      <h4>导入结果：</h4>
      <div class="result-item success">
        <span>✅ {{ singleUploadResult.title || "未知标题" }}</span>
        <span class="result-msg">{{ singleUploadResult.message }}</span>
      </div>
      <div v-if="singleUploadResult.word_count" class="single-result-detail">
        <span>📝 字数: {{ singleWordCount }}万</span>
        <span>📖 章节: {{ singleUploadResult.chapter_count || 0 }}</span>
        <span>📋 格式: {{ singleUploadResult.format_info || "txt" }}</span>
        <span v-if="singleUploadResult.analysis_status === 'analyzing'">
          ⏳ 正在自动分析风格...
        </span>
      </div>
      <div v-if="singleUploadResult.style_notes" class="single-style-notes">
        <h5>🎨 风格特征</h5>
        <p>{{ singleUploadResult.style_notes }}</p>
      </div>
      <div v-if="singleChaptersPreview.length" class="single-chapters-preview">
        <h5>📋 章节预览 (前{{ singleChaptersPreview.length }}章)</h5>
        <div
          v-for="(chapter, index) in singleChaptersPreview"
          :key="index"
          class="chapter-preview-item"
        >
          <span class="ch-idx">{{ index + 1 }}</span>
          <span class="ch-name">{{ chapter.title || chapter }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from "vue";

const props = defineProps({
  singleUploadResult: { type: Object, default: null },
});

defineEmits(["single-upload", "single-drop"]);

const singleFileInput = ref(null);

const singleWordCount = computed(() =>
  ((props.singleUploadResult?.word_count || 0) / 10000).toFixed(1),
);

const singleChaptersPreview = computed(() =>
  (props.singleUploadResult?.chapters_preview || []).slice(0, 5),
);
</script>

<style scoped>
.import-section {
  min-height: 300px;
}

.import-hint {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 15px;
}

.upload-area {
  border: 2px dashed var(--border-gold);
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.upload-area:hover {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.05);
}

.upload-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

.upload-hint {
  color: var(--ink-medium);
  font-size: 12px;
  margin-top: 8px;
}

.upload-results {
  margin-top: 20px;
  padding: 15px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  max-height: 300px;
  overflow-y: auto;
}

.upload-results h4 {
  color: var(--gold-accent);
  margin-bottom: 10px;
}

.result-item {
  display: flex;
  justify-content: space-between;
  padding: 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  font-size: 13px;
}

.result-item.success {
  color: var(--jade-light);
}

.result-msg {
  color: var(--ink-light);
  font-size: 12px;
}

.hidden-file-input {
  display: none;
}

.single-result-detail {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  padding: 10px;
  margin-top: 8px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  font-size: 12px;
  color: var(--ink-light);
}

.single-style-notes {
  margin-top: 12px;
  padding: 10px;
  background: rgba(212, 168, 67, 0.08);
  border-left: 3px solid var(--gold-accent);
  border-radius: 4px;
}

.single-style-notes h5,
.single-chapters-preview h5 {
  color: var(--gold-accent);
  margin-bottom: 8px;
  font-size: 13px;
}

.single-style-notes p {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
}

.single-chapters-preview {
  margin-top: 12px;
}

.chapter-preview-item {
  display: flex;
  gap: 8px;
  padding: 5px 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  font-size: 12px;
}

.chapter-preview-item .ch-idx {
  color: var(--gold-accent);
  min-width: 24px;
}

.chapter-preview-item .ch-name {
  color: var(--ink-light);
}
</style>
