<template>
  <div v-if="items.length" class="issue-list" :data-testid="testid">
    <div
      v-for="item in items"
      :key="itemKey(item)"
      class="issue-row"
      :class="variant"
    >
      <strong>{{ item.code || item.type || fallbackType }}</strong>
      <p>{{ item.message || item.reason || item.detail || fallbackMessage }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed } from "vue";
import { itemKey } from "../../utils/narrativeDiagnosticsView";

const props = defineProps({
  items: { type: Array, required: true },
  variant: { type: String, required: true },
});

const testid = computed(() =>
  props.variant === "blocker" ? "narrative-blockers" : "narrative-warnings",
);
const fallbackType = computed(() =>
  props.variant === "blocker" ? "blocker" : "warning",
);
const fallbackMessage = computed(() =>
  props.variant === "blocker" ? "需要复核叙事上下文门槛" : "存在叙事上下文警告",
);
</script>

<style scoped>
.issue-list {
  display: grid;
  gap: 8px;
  margin-top: 12px;
}

.issue-row {
  padding: 10px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.12);
}

.issue-row.blocker {
  border-left: 3px solid var(--cinnabar-light);
}

.issue-row.warning {
  border-left: 3px solid var(--gold-accent);
}

.issue-row p {
  margin: 4px 0 0;
  color: var(--ink-light);
  font-size: 13px;
}
</style>
