<template>
  <section
    class="product-workspace gothic-card"
    data-testid="product-workspace"
    aria-label="Web 创作工作台"
  >
    <ProductWorkspaceHeader :loading="loading" @refresh="refreshWorkspace" />

    <div v-if="novels.length === 0" class="workspace-empty">
      暂无作品。创建书卷后，工作台会显示任务、发布检查和导出入口。
    </div>

    <template v-else>
      <ProductWorkspaceFocusGrid
        v-model:selected-novel-id="selectedNovelId"
        :novels="novels"
        :selected-novel="selectedNovel"
        :readiness="readiness"
        :readiness-loading="readinessLoading"
        :active-task-count="activeTaskCount"
        :checkpoint-count="checkpointCount"
        :failed-task-count="failedTaskCount"
        :task-hint="taskHint"
        @open-novel="$emit('open-novel', selectedNovelId)"
        @open-editor="$emit('open-editor', selectedNovelId)"
        @start-generation="$emit('start-generation', selectedNovelId)"
      />

      <CreationJourneyPanel
        :novel-id="selectedNovelId"
        @run-action="runNextAction"
      />

      <OperationsSummaryCard
        v-if="operationsSummary"
        :summary="operationsSummary"
        :health-level="operationsHealthLevel"
        :health-label="operationsHealthLevelLabel"
        :task-label="operationsTaskLabel"
        :readiness-label="operationsReadinessLabel"
        :semantic-label="operationsSemanticLabel"
        :narrative-label="operationsNarrativeLabel"
        :go-no-go-label="operationsGoNoGoLabel"
        :shadow-prompt-label="operationsShadowPromptLabel"
        :actions="operationActions"
        @run-action="runOperationAction"
      />

      <NextActionsList :actions="nextActions" @run-action="runNextAction" />
    </template>
  </section>
</template>

<script setup>
import CreationJourneyPanel from "./creation-journey/CreationJourneyPanel.vue";
import NextActionsList from "./product-workspace/NextActionsList.vue";
import OperationsSummaryCard from "./product-workspace/OperationsSummaryCard.vue";
import ProductWorkspaceFocusGrid from "./product-workspace/ProductWorkspaceFocusGrid.vue";
import ProductWorkspaceHeader from "./product-workspace/ProductWorkspaceHeader.vue";
import { useProductWorkspace } from "../composables/useProductWorkspace";

const props = defineProps({
  novels: { type: Array, default: () => [] },
});

const emit = defineEmits([
  "open-novel",
  "open-editor",
  "start-generation",
  "open-readiness",
  "open-narrative",
  "open-tasks",
  "open-export",
  "open-references",
]);

const {
  activeTaskCount,
  checkpointCount,
  failedTaskCount,
  loading,
  nextActions,
  operationActions,
  operationsGoNoGoLabel,
  operationsHealthLevel,
  operationsHealthLevelLabel,
  operationsNarrativeLabel,
  operationsReadinessLabel,
  operationsSemanticLabel,
  operationsShadowPromptLabel,
  operationsSummary,
  operationsTaskLabel,
  readiness,
  readinessLoading,
  refreshWorkspace,
  runNextAction,
  runOperationAction,
  selectedNovel,
  selectedNovelId,
  taskHint,
} = useProductWorkspace(props, emit);
</script>

<style scoped>
.product-workspace {
  margin-bottom: 24px;
  padding: 22px;
}
.workspace-empty {
  padding: 24px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}

@media (max-width: 900px) {
  .operations-summary,
  .next-actions {
    grid-template-columns: 1fr;
  }
}
</style>
