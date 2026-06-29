<template>
  <div v-if="loading" class="loading-container">
    <div class="loading-gothic"></div>
  </div>

  <EmptyState
    v-else-if="novels.length === 0"
    icon="📚"
    title="尚无书卷"
    description="点击上方按钮开卷创作..."
    action-text="✨ 创建新小说"
    @action="$emit('create')"
  />

  <NovelCardGrid
    v-else
    :novels="novels"
    @delete="$emit('delete', $event)"
    @edit="$emit('edit', $event)"
    @view="$emit('view', $event)"
  />
</template>

<script setup>
import EmptyState from "../EmptyState.vue";
import NovelCardGrid from "./NovelCardGrid.vue";

defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
  novels: {
    type: Array,
    required: true,
  },
});

defineEmits(["create", "delete", "edit", "view"]);
</script>

<style scoped>
.loading-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 80px;
}
</style>
