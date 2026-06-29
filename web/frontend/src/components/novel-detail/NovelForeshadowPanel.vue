<template>
  <div>
    <div id="section-foreshadows" class="section gothic-card">
      <div class="section-header">
        <h3>🎭 伏笔管理</h3>
        <div class="foreshadow-actions">
          <button
            class="btn-gothic btn-small"
            aria-label="添加伏笔"
            @click="$emit('open-dialog')"
          >
            ➕ 添加伏笔
          </button>
          <button
            class="btn-gothic btn-small"
            aria-label="刷新伏笔"
            @click="$emit('refresh')"
          >
            🔄 刷新
          </button>
        </div>
      </div>

      <NovelUrgentForeshadowList
        :urgent-foreshadows="urgentForeshadows"
        @resolve="$emit('resolve', $event)"
      />

      <div v-if="foreshadows.length === 0" class="empty-hint">
        <p>暂无伏笔记录。伏笔可以让故事更有深度和悬念。</p>
      </div>

      <NovelForeshadowList
        v-else
        :foreshadows="foreshadows"
        :status-text="statusText"
        @resolve="$emit('resolve', $event)"
      />
    </div>

    <NovelForeshadowDialog
      :show-dialog="showDialog"
      :new-foreshadow="newForeshadow"
      @close="$emit('close-dialog')"
      @create="$emit('create')"
      @update-field="$emit('update:new-foreshadow-field', $event)"
    />
  </div>
</template>

<script setup>
import NovelForeshadowDialog from "./NovelForeshadowDialog.vue";
import NovelForeshadowList from "./NovelForeshadowList.vue";
import NovelUrgentForeshadowList from "./NovelUrgentForeshadowList.vue";

defineProps({
  foreshadows: { type: Array, default: () => [] },
  urgentForeshadows: { type: Array, default: () => [] },
  showDialog: { type: Boolean, default: false },
  newForeshadow: {
    type: Object,
    default: () => ({
      description: "",
      chapter_planted: 1,
      expected_payoff_chapter: null,
      importance: "normal",
    }),
  },
  statusText: { type: Function, required: true },
});

defineEmits([
  "open-dialog",
  "close-dialog",
  "refresh",
  "resolve",
  "update:new-foreshadow-field",
  "create",
]);
</script>

<style scoped>
.section {
  margin-bottom: 20px;
  padding: 25px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  color: var(--cinnabar);
  margin: 0;
}

.empty-hint {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
  border: 2px dashed var(--border-cinnabar);
  border-radius: 8px;
}

.foreshadow-actions {
  display: flex;
  gap: 8px;
}
</style>
