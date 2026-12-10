<template>
  <div
    v-if="show"
    class="modal-overlay"
    @click.self="$emit('close')"
    @keydown.escape="$emit('close')"
  >
    <div
      class="modal-content gothic-card"
      role="dialog"
      aria-modal="true"
      aria-label="批量导入"
    >
      <h3 class="cinnabar-text modal-title">📂 批量导入参考网文</h3>

      <ReferenceImportTabs
        :import-tab="importTab"
        @update:import-tab="$emit('update:import-tab', $event)"
      />

      <ReferenceJsonImportSection
        v-if="importTab === 'json'"
        :json-import-data="jsonImportData"
        :json-placeholder="jsonPlaceholder"
        @update:json-import-data="$emit('update:json-import-data', $event)"
        @batch-import-json="$emit('batch-import-json')"
        @close="$emit('close')"
      />

      <ReferenceBatchUploadSection
        v-if="importTab === 'txt'"
        :upload-results="uploadResults"
        @batch-upload="$emit('batch-upload', $event)"
        @batch-drop="$emit('batch-drop', $event)"
      />

      <ReferenceSingleUploadSection
        v-if="importTab === 'single'"
        :single-upload-result="singleUploadResult"
        @single-upload="$emit('single-upload', $event)"
        @single-drop="$emit('single-drop', $event)"
      />

      <ReferenceDirectoryImportSection
        v-if="importTab === 'directory'"
        :directory-path="directoryPath"
        :directory-recursive="directoryRecursive"
        :directory-auto-analyze="directoryAutoAnalyze"
        :directory-max-files="directoryMaxFiles"
        :directory-importing="directoryImporting"
        :directory-result="directoryResult"
        @update:directory-path="$emit('update:directory-path', $event)"
        @update:directory-recursive="
          $emit('update:directory-recursive', $event)
        "
        @update:directory-auto-analyze="
          $emit('update:directory-auto-analyze', $event)
        "
        @update:directory-max-files="
          $emit('update:directory-max-files', $event)
        "
        @import-directory="$emit('import-directory')"
      />

      <ReferenceLinksImportSection
        v-if="importTab === 'links'"
        :link-urls="linkUrls"
        :links-auto-analyze="linksAutoAnalyze"
        :links-importing="linksImporting"
        :links-result="linksResult"
        @update:link-urls="$emit('update:link-urls', $event)"
        @update:links-auto-analyze="$emit('update:links-auto-analyze', $event)"
        @import-links="$emit('import-links')"
      />
    </div>
  </div>
</template>

<script setup>
import ReferenceBatchUploadSection from "./ReferenceBatchUploadSection.vue";
import ReferenceDirectoryImportSection from "./ReferenceDirectoryImportSection.vue";
import ReferenceImportTabs from "./ReferenceImportTabs.vue";
import ReferenceJsonImportSection from "./ReferenceJsonImportSection.vue";
import ReferenceLinksImportSection from "./ReferenceLinksImportSection.vue";
import ReferenceSingleUploadSection from "./ReferenceSingleUploadSection.vue";

defineProps({
  show: { type: Boolean, default: false },
  importTab: { type: String, default: "json" },
  jsonImportData: { type: String, default: "" },
  uploadResults: { type: Array, default: () => [] },
  singleUploadResult: { type: Object, default: null },
  directoryPath: { type: String, default: "" },
  directoryRecursive: { type: Boolean, default: true },
  directoryAutoAnalyze: { type: Boolean, default: true },
  directoryMaxFiles: { type: Number, default: 1000 },
  directoryImporting: { type: Boolean, default: false },
  directoryResult: { type: Object, default: null },
  linkUrls: { type: String, default: "" },
  linksAutoAnalyze: { type: Boolean, default: true },
  linksImporting: { type: Boolean, default: false },
  linksResult: { type: Object, default: null },
});

defineEmits([
  "close",
  "update:import-tab",
  "update:json-import-data",
  "batch-import-json",
  "batch-upload",
  "batch-drop",
  "single-upload",
  "single-drop",
  "update:directory-path",
  "update:directory-recursive",
  "update:directory-auto-analyze",
  "update:directory-max-files",
  "import-directory",
  "update:link-urls",
  "update:links-auto-analyze",
  "import-links",
]);

const jsonPlaceholder = `[
  {
    "title": "斗破苍穹",
    "author": "天蚕土豆",
    "plot_types": "玄幻,热血",
    "tags": "废柴逆袭,升级流",
    "summary": "三十年河东三十年河西，莫欺少年穷..."
  }
]`;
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

.modal-title {
  margin-bottom: 20px;
}
</style>
