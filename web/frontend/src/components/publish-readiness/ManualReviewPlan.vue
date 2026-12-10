<template>
  <div class="manual-review-block" data-testid="manual-review-plan">
    <div class="threshold-head">
      <h4>人工抽样复核</h4>
      <span>{{ plan.content_included ? "包含正文" : "不保存正文" }}</span>
    </div>
    <div class="manual-review-summary">
      <span>建议结论：{{ verdictText(plan.recommended_verdict) }}</span>
      <span>抽样 {{ plan.summary?.sample_count || 0 }} 章</span>
      <span>{{ plan.summary?.warnings || 0 }} 警告</span>
    </div>
    <div v-if="sampleChapters.length" class="sample-list">
      <button
        v-for="chapter in sampleChapters"
        :key="chapter.chapter_number"
        class="sample-row"
        data-testid="manual-review-sample"
        :aria-label="`抽看第${chapter.chapter_number}章`"
        @click="$emit('open-chapter-number', chapter.chapter_number)"
      >
        <strong>#{{ chapter.chapter_number }} {{ chapter.title }}</strong>
        <span>{{ chapter.word_count || 0 }} 字</span>
        <small>{{ chapter.reasons?.map(reasonText).join("、") }}</small>
      </button>
    </div>
    <div class="manual-checklist">
      <div v-for="item in plan.checklist" :key="item">
        {{ item }}
      </div>
    </div>
    <div class="recommended-tags">
      <span v-for="tag in plan.recommended_tags" :key="tag">{{ tag }}</span>
    </div>
    <button
      class="btn-gothic btn-primary btn-small"
      data-testid="manual-review-apply"
      @click="$emit('apply')"
    >
      使用建议填入校准
    </button>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { reasonText, verdictText } from "../../utils/publishReadinessView";

const props = defineProps({
  plan: { type: Object, required: true },
});

defineEmits(["apply", "open-chapter-number"]);

const sampleChapters = computed(() => props.plan?.sample_chapters || []);
</script>

<style scoped>
.manual-review-block {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.threshold-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  margin-bottom: 12px;
}

.threshold-head h4 {
  margin: 0;
  color: var(--gold-accent);
  font-size: 15px;
}

.threshold-head span {
  color: var(--ink-light);
  font-size: 12px;
}

.manual-review-summary,
.recommended-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}

.manual-review-summary span,
.recommended-tags span {
  padding: 5px 9px;
  border: 1px solid var(--border-ink);
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.12);
  font-size: 12px;
}

.sample-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 10px;
}

.sample-row {
  display: grid;
  gap: 4px;
  min-height: 88px;
  padding: 10px 12px;
  text-align: left;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
  cursor: pointer;
}

.sample-row:hover {
  border-color: rgba(212, 168, 67, 0.55);
  background: rgba(212, 168, 67, 0.1);
}

.sample-row strong {
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.4;
}

.sample-row span,
.sample-row small {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.4;
}

.manual-checklist {
  display: grid;
  gap: 6px;
  margin-bottom: 10px;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.5;
}

@media (max-width: 760px) {
  .sample-list {
    grid-template-columns: 1fr;
  }
}
</style>
