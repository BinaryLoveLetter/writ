<template>
  <aside
    v-if="open"
    class="revision-history-drawer"
    data-testid="revision-history-drawer"
    aria-label="修订历史"
  >
    <header>
      <strong>修订历史</strong
      ><button type="button" class="close-button" @click="$emit('close')">
        关闭
      </button>
    </header>
    <div class="batch-summary">
      <span>批次 {{ batch?.batch_id || "未命名" }}</span
      ><span>{{ revisionHistoryStatusText(batch?.status) }}</span>
    </div>
    <div class="history-items">
      <article v-for="item in normalizedItems" :key="item.chapterNumber">
        <div>
          <strong>#{{ item.chapterNumber }} {{ item.title }}</strong
          ><span>{{ revisionHistoryStatusText(item.status) }}</span>
        </div>
        <button
          v-if="item.status === 'applied'"
          type="button"
          class="btn-gothic btn-small"
          :data-testid="`revision-history-undo-${item.chapterNumber}`"
          :disabled="loading"
          @click="$emit('undo-item', item)"
        >
          撤销本章
        </button>
      </article>
    </div>
    <button
      v-if="hasAppliedItems"
      type="button"
      class="btn-gothic btn-small btn-danger"
      data-testid="revision-history-undo-batch"
      :disabled="loading"
      @click="$emit('undo-batch')"
    >
      撤销整批
    </button>
  </aside>
</template>

<script setup>
import { computed } from "vue";
import {
  normalizeRevisionBatchItems,
  revisionHistoryStatusText,
} from "../../utils/revisionBatchView";

const props = defineProps({
  open: { type: Boolean, default: false },
  batch: { type: Object, default: null },
  items: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
});
defineEmits(["close", "undo-item", "undo-batch"]);
const normalizedItems = computed(() =>
  normalizeRevisionBatchItems(props.items),
);
const hasAppliedItems = computed(() =>
  normalizedItems.value.some((item) => item.status === "applied"),
);
</script>

<style scoped>
.revision-history-drawer {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.22);
}
header,
.batch-summary,
.history-items article {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.batch-summary,
.history-items {
  color: var(--ink-light);
  font-size: 12px;
}
.history-items {
  display: grid;
  gap: 5px;
}
.history-items article {
  padding: 5px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.close-button {
  border: 0;
  color: var(--gold-light);
  background: transparent;
  cursor: pointer;
}
</style>
