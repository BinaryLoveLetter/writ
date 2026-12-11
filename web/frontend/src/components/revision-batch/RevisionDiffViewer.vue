<template>
  <section class="revision-diff-viewer" data-testid="revision-diff-viewer">
    <header>
      <strong>修订 Diff</strong><span>{{ normalizedItems.length }} 章</span>
    </header>
    <div v-if="normalizedItems.length" class="diff-list">
      <article
        v-for="item in normalizedItems"
        :key="item.chapterNumber"
        class="diff-item"
      >
        <div class="diff-summary">
          <strong>#{{ item.chapterNumber }} {{ item.title }}</strong>
          <span
            >+{{ summary(item).addedWords }} / -{{
              summary(item).removedWords
            }}
            词</span
          >
          <span>{{ summary(item).changedParagraphs }} 段</span>
          <span v-if="summary(item).qualityBefore != null"
            >质量 {{ summary(item).qualityBefore }} →
            {{ summary(item).qualityAfter ?? "-" }}</span
          >
        </div>
        <div v-if="summary(item).dimensions.length" class="diff-dimensions">
          <span
            v-for="dimension in summary(item).dimensions"
            :key="dimension"
            >{{ dimension }}</span
          >
        </div>
        <details v-if="item.diff?.diff_lines?.length">
          <summary>查看 unified diff</summary>
          <pre
            class="diff-lines"
          ><code>{{ item.diff.diff_lines.join("\n") }}</code></pre>
        </details>
      </article>
    </div>
    <p v-else class="diff-empty">暂无 Diff。</p>
  </section>
</template>

<script setup>
import { computed } from "vue";
import {
  normalizeRevisionBatchItems,
  revisionDiffSummary,
} from "../../utils/revisionBatchView";

const props = defineProps({ items: { type: Array, default: () => [] } });
const normalizedItems = computed(() =>
  normalizeRevisionBatchItems(props.items),
);
const summary = revisionDiffSummary;
</script>

<style scoped>
.revision-diff-viewer {
  display: grid;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
}
header,
.diff-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.diff-list {
  display: grid;
  gap: 8px;
}
.diff-item {
  padding: 8px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 5px;
}
.diff-summary {
  color: var(--ink-light);
  font-size: 12px;
}
.diff-dimensions {
  display: flex;
  gap: 4px;
  margin: 5px 0;
}
.diff-dimensions span {
  padding: 2px 5px;
  border-radius: 3px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.12);
  font-size: 11px;
}
.diff-lines {
  max-height: 220px;
  overflow: auto;
  margin: 6px 0 0;
  padding: 8px;
  color: var(--ink-light);
  background: rgba(0, 0, 0, 0.2);
  font-size: 11px;
  white-space: pre-wrap;
}
.diff-empty {
  color: var(--ink-light);
  font-size: 12px;
}
</style>
