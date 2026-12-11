<template>
  <section class="revision-batch-builder" data-testid="revision-batch-builder">
    <header>
      <strong>批量修订候选</strong>
      <span>{{ selectedCount }}/{{ normalizedItems.length }} 章已选</span>
    </header>
    <div class="range-fields">
      <label
        >起始章节<input v-model.number="startChapter" type="number" min="1"
      /></label>
      <label
        >结束章节<input v-model.number="endChapter" type="number" min="1"
      /></label>
    </div>
    <div v-if="normalizedItems.length" class="builder-items">
      <label v-for="item in normalizedItems" :key="item.chapterNumber">
        <input
          v-model="selected[item.chapterNumber]"
          type="checkbox"
          :data-testid="`revision-batch-select-${item.chapterNumber}`"
        />
        <span>#{{ item.chapterNumber }} {{ item.title }}</span>
      </label>
    </div>
    <p v-else class="builder-empty">暂无可构建的修订候选。</p>
    <div class="builder-actions">
      <button
        type="button"
        class="btn-gothic btn-small"
        data-testid="revision-batch-preview"
        :disabled="!selectedCount || loading"
        @click="emitPayload(true, false)"
      >
        {{ loading ? "预览中..." : "预览 Diff" }}
      </button>
      <button
        type="button"
        class="btn-gothic btn-small btn-primary"
        data-testid="revision-batch-apply"
        :disabled="!selectedCount || loading || applyLoading"
        @click="emitPayload(false, true)"
      >
        {{ applyLoading ? "应用中..." : "确认应用" }}
      </button>
    </div>
  </section>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import {
  normalizeRevisionBatchItems,
  revisionBatchPayload,
} from "../../utils/revisionBatchView";

const props = defineProps({
  items: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  applyLoading: { type: Boolean, default: false },
  startChapter: { type: Number, default: null },
  endChapter: { type: Number, default: null },
});
const emit = defineEmits(["preview", "apply"]);
const normalizedItems = computed(() =>
  normalizeRevisionBatchItems(props.items),
);
const selected = ref({});
const startChapter = ref(props.startChapter);
const endChapter = ref(props.endChapter);

watch(
  () => props.items,
  (items) => {
    selected.value = Object.fromEntries(
      normalizeRevisionBatchItems(items).map((item) => [
        item.chapterNumber,
        true,
      ]),
    );
  },
  { immediate: true, deep: true },
);

const selectedCount = computed(
  () => Object.values(selected.value).filter(Boolean).length,
);

function emitPayload(previewOnly, confirmApply) {
  const selectedChapterNumbers = Object.entries(selected.value)
    .filter(([, enabled]) => enabled)
    .map(([chapterNumber]) => Number(chapterNumber));
  emit(
    previewOnly ? "preview" : "apply",
    revisionBatchPayload({
      items: normalizedItems.value,
      selectedChapterNumbers,
      startChapter: startChapter.value,
      endChapter: endChapter.value,
      previewOnly,
      confirmApply,
    }),
  );
}
</script>

<style scoped>
.revision-batch-builder {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
}
header,
.range-fields,
.builder-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.range-fields label {
  display: flex;
  align-items: center;
  gap: 5px;
  color: var(--ink-light);
  font-size: 12px;
}
.range-fields input {
  width: 72px;
}
.builder-items {
  display: grid;
  gap: 4px;
  max-height: 180px;
  overflow-y: auto;
}
.builder-items label {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--paper-white);
  font-size: 12px;
}
.builder-empty {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
