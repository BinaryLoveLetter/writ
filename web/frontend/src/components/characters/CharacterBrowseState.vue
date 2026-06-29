<template>
  <div v-if="!novelId" class="no-novel-hint gothic-card">
    <p>请先选择一部小说来管理角色</p>
  </div>

  <div v-if="loading" class="loading-container">
    <div class="loading-gothic"></div>
  </div>

  <EmptyState
    v-else-if="characters.length === 0"
    icon="👥"
    title="暂无角色"
    description="点击右上角按钮创建第一个角色..."
    action-text="✨ 创建新角色"
    @action="$emit('create')"
  />

  <CharacterCardGrid
    v-else
    :characters="characters"
    @delete="$emit('delete', $event)"
    @edit="$emit('edit', $event)"
  />
</template>

<script setup>
import EmptyState from "../EmptyState.vue";
import CharacterCardGrid from "./CharacterCardGrid.vue";

defineProps({
  characters: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
  novelId: {
    type: [Number, String],
    default: null,
  },
});

defineEmits(["create", "delete", "edit"]);
</script>

<style scoped>
.no-novel-hint {
  text-align: center;
  padding: 60px 20px;
  color: var(--ink-light);
  font-size: 15px;
  letter-spacing: 1px;
}

.loading-container {
  display: flex;
  justify-content: center;
  padding: 60px;
}
</style>
