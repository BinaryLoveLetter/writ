<template>
  <div class="page-header">
    <button class="btn-back" aria-label="返回" @click="$emit('back')">
      ← 返回
    </button>
    <h2 class="title-gothic">👥 角色管理</h2>
    <div v-if="!hasRouteNovel" class="novel-selector">
      <select
        :value="selectedNovelId"
        class="input-gothic novel-select"
        aria-label="选择小说"
        @change="$emit('update:selectedNovelId', $event.target.value)"
      >
        <option value="">-- 选择小说 --</option>
        <option v-for="novel in novels" :key="novel.id" :value="novel.id">
          {{ novel.title }}
        </option>
      </select>
    </div>
    <template v-if="novelId">
      <button
        class="btn-gothic"
        aria-label="创建新角色"
        @click="$emit('create')"
      >
        ✨ 创建新角色
      </button>
      <button
        class="btn-gothic"
        aria-label="从模板创建"
        @click="$emit('template')"
      >
        📋 从模板创建
      </button>
      <button
        class="btn-gothic"
        aria-label="批量创建"
        style="border-color: #9c27b0"
        @click="$emit('batch')"
      >
        📝 批量创建
      </button>
      <button
        class="btn-gothic"
        aria-label="角色关系图"
        @click="$emit('relationship')"
      >
        🔗 关系图
      </button>
    </template>
  </div>
</template>

<script setup>
defineProps({
  hasRouteNovel: {
    type: Boolean,
    default: false,
  },
  novelId: {
    type: [String, Number],
    default: "",
  },
  novels: {
    type: Array,
    default: () => [],
  },
  selectedNovelId: {
    type: [String, Number],
    default: "",
  },
});

defineEmits([
  "back",
  "batch",
  "create",
  "relationship",
  "template",
  "update:selectedNovelId",
]);
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  gap: 12px;
}

.novel-selector {
  flex: 0 0 auto;
}

.novel-select {
  width: 200px;
  padding: 8px 12px;
  font-size: 13px;
}

.btn-back {
  background: none;
  border: 1px solid var(--border-cinnabar, #333);
  color: var(--ink-light, #999);
  padding: 6px 14px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
  white-space: nowrap;
}

.btn-back:hover {
  border-color: var(--cinnabar, #8b0000);
  color: var(--cinnabar, #8b0000);
}
</style>
