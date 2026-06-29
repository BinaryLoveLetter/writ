<template>
  <div
    v-if="show"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card preview-modal"
      role="dialog"
      aria-modal="true"
      aria-label="全文阅读"
    >
      <ReferencePreviewHeader
        :reference="reference"
        :show-chapter-list="showChapterList"
        @close="$emit('close')"
        @toggle-chapter-list="$emit('toggle-chapter-list')"
      />

      <div class="reader-layout">
        <ReferenceChapterSidebar
          v-if="showChapterList"
          :chapter-list="chapterList"
          :chapter-loading="chapterLoading"
          :current-chapter-index="currentChapterIndex"
          @jump-to-chapter="$emit('jump-to-chapter', $event)"
        />

        <ReferenceReaderPane
          ref="readerPaneRef"
          :chapter-list="chapterList"
          :current-chapter-index="currentChapterIndex"
          :current-chapter-title="currentChapterTitle"
          :preview-loading="previewLoading"
          :preview-text="previewText"
          :preview-loading-more="previewLoadingMore"
          :preview-offset="previewOffset"
          :preview-total-length="previewTotalLength"
          :has-next-chapter="hasNextChapter"
          @next-chapter="$emit('next-chapter')"
          @previous-chapter="$emit('previous-chapter')"
          @reader-scroll="$emit('reader-scroll', $event)"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import ReferenceChapterSidebar from "./ReferenceChapterSidebar.vue";
import ReferencePreviewHeader from "./ReferencePreviewHeader.vue";
import ReferenceReaderPane from "./ReferenceReaderPane.vue";

defineProps({
  show: { type: Boolean, default: false },
  reference: { type: Object, default: null },
  showChapterList: { type: Boolean, default: false },
  chapterList: { type: Array, default: () => [] },
  chapterLoading: { type: Boolean, default: false },
  currentChapterIndex: { type: Number, default: -1 },
  currentChapterTitle: { type: String, default: "" },
  previewLoading: { type: Boolean, default: false },
  previewText: { type: String, default: "" },
  previewLoadingMore: { type: Boolean, default: false },
  previewOffset: { type: Number, default: 0 },
  previewTotalLength: { type: Number, default: 0 },
  hasNextChapter: { type: Boolean, default: false },
});

defineEmits([
  "close",
  "toggle-chapter-list",
  "jump-to-chapter",
  "previous-chapter",
  "next-chapter",
  "reader-scroll",
]);

const readerPaneRef = ref(null);

function scrollContentToTop() {
  readerPaneRef.value?.scrollContentToTop?.();
}

defineExpose({
  scrollContentToTop,
});
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 700px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.preview-modal {
  max-width: 1100px;
  width: 98%;
  max-height: 95vh;
  display: flex;
  flex-direction: column;
}

.reader-layout {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>
