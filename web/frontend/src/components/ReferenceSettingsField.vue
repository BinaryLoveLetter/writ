<template>
  <div class="reference-settings" :aria-busy="loading || disabled">
    <label :for="`${idPrefix}-mode`" class="reference-label">参考模式</label>
    <select
      :id="`${idPrefix}-mode`"
      :value="referenceMode"
      :disabled="disabled"
      :aria-describedby="`${idPrefix}-help`"
      class="reference-mode"
      data-testid="reference-mode"
      @change="$emit('update:reference-mode', $event.target.value)"
    >
      <option value="auto">自动参考</option>
      <option value="manual">手动参考</option>
      <option value="off">不使用参考</option>
    </select>
    <p :id="`${idPrefix}-help`" class="reference-help" aria-live="polite">
      <template v-if="referenceMode === 'auto'">
        系统按本书题材自动选择最多 3 部作品，忽略保留的手动选择。
      </template>
      <template v-else-if="referenceMode === 'manual'">
        {{
          selectedRefIds.length
            ? "仅使用你选中的作品，不会自动补选其他作品。"
            : "未选择作品，本次不会引用外部参考"
        }}
      </template>
      <template v-else>
        不使用外部参考作品；本书设定和前文记忆仍会使用。
      </template>
    </p>

    <template v-if="referenceMode === 'manual'">
      <p v-if="loading" class="reference-help" role="status">
        正在加载参考作品…
      </p>
      <p v-if="loadError" class="reference-error" role="alert">
        {{ loadError }}
        <button
          type="button"
          class="reference-retry"
          :disabled="loading || disabled"
          @click="$emit('reload')"
        >
          重试
        </button>
      </p>
      <div v-if="choices.length" class="ref-list">
        <label
          v-for="reference in choices"
          :key="reference.id"
          class="ref-item"
          :class="{ selected: selectedRefIds.includes(reference.id) }"
        >
          <input
            type="checkbox"
            :checked="selectedRefIds.includes(reference.id)"
            :disabled="
              disabled ||
              (selectedRefIds.length >= 3 &&
                !selectedRefIds.includes(reference.id))
            "
            @change="$emit('toggle-ref', reference.id)"
          />
          <span class="ref-title">{{ reference.title }}</span>
          <span v-if="reference.plot_types" class="ref-genre">{{
            reference.plot_types
          }}</span>
          <span class="ref-analysis" :class="referenceAnalysisState(reference)">
            {{ referenceAnalysisLabel(reference) }}
          </span>
        </label>
      </div>
      <p v-else-if="!loading && !loadError" class="reference-help">
        暂无可选参考作品。
      </p>
      <p class="reference-help">
        已选 {{ selectedRefIds.length }}/3 部；最多选择 3
        部。未分析作品也可选，实际生成前会按需分析。
      </p>
    </template>
    <p class="reference-scope">保存后用于本书后续章节、整本和批量生成。</p>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { hasUsableStyleNotes } from "../utils/editorReferences";

const props = defineProps({
  idPrefix: { type: String, default: "reference-settings" },
  referenceMode: { type: String, default: "auto" },
  selectedRefIds: { type: Array, default: () => [] },
  availableRefs: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  loadError: { type: String, default: "" },
  disabled: { type: Boolean, default: false },
});

defineEmits(["update:reference-mode", "toggle-ref", "reload"]);

function referenceAnalysisState(reference) {
  if (reference.analysis_status === "failed") return "failed";
  return hasUsableStyleNotes(reference) ? "complete" : "pending";
}

function referenceAnalysisLabel(reference) {
  return {
    complete: "已分析",
    pending: "待分析",
    failed: "分析失败",
  }[referenceAnalysisState(reference)];
}

const choices = computed(() => {
  const byId = new Map(
    props.availableRefs.map((reference) => [
      String(reference.id).trim(),
      { ...reference, id: String(reference.id).trim() },
    ]),
  );
  for (const id of props.selectedRefIds) {
    if (!byId.has(id))
      byId.set(id, { id, title: `已选作品 #${id}（不在当前候选列表中）` });
  }
  return [...byId.values()];
});
</script>

<style scoped>
.reference-settings {
  min-width: 0;
}
.reference-label {
  display: block;
  margin-bottom: 6px;
  color: var(--ink-light);
  font-size: 13px;
}
.reference-mode {
  width: 100%;
  min-height: 36px;
  padding: 8px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font: inherit;
  font-size: 13px;
}
.reference-mode:focus-visible,
.reference-retry:focus-visible,
.ref-item:focus-within {
  outline: 2px solid var(--gold-accent);
  outline-offset: 2px;
}
.reference-help,
.reference-scope {
  margin: 8px 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--ink-light);
}
.reference-scope {
  margin-bottom: 0;
}
.reference-error {
  font-size: 12px;
  line-height: 1.6;
  color: var(--paper-white);
}
.reference-retry {
  margin-left: 8px;
  padding: 3px 8px;
  background: var(--bg-tertiary);
  color: var(--gold-light);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  cursor: pointer;
}
.ref-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 200px;
  overflow-y: auto;
  padding: 3px;
}
.ref-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 8px;
  border: 1px solid transparent;
  border-radius: 4px;
  color: var(--ink-light);
  font-size: 12px;
  cursor: pointer;
}
.ref-item input {
  margin-top: 3px;
  flex-shrink: 0;
  accent-color: var(--gold-accent);
}
.ref-item.selected {
  background: rgba(212, 168, 67, 0.12);
  color: var(--gold-light);
  border-color: var(--border-gold);
}
.ref-title {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}
.ref-analysis {
  margin-left: auto;
  padding: 2px 6px;
  border-radius: 10px;
  font-size: 10px;
  white-space: nowrap;
}

.ref-analysis.complete {
  color: #8fe28f;
  background: rgba(76, 175, 80, 0.14);
}

.ref-analysis.pending {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.12);
}

.ref-analysis.failed {
  color: #ef5350;
  background: rgba(239, 83, 80, 0.14);
}

.ref-genre {
  max-width: 35%;
  font-size: 10px;
  overflow-wrap: anywhere;
}
</style>
