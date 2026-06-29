<template>
  <section
    class="character-status-cards"
    data-testid="character-status-cards"
    aria-label="人物动态状态"
  >
    <div class="status-header">
      <h3 class="status-title">📡 人物动态状态</h3>
      <span class="status-hint">章节生成后自动提取，也可手动编辑</span>
    </div>

    <div v-if="loading" class="status-loading">加载中...</div>
    <div v-else-if="error" class="status-error">{{ error }}</div>
    <div v-else-if="!statusList.length" class="status-empty">
      暂无人物状态数据。生成章节后将自动提取。
    </div>

    <div v-else class="status-grid" data-testid="character-status-grid">
      <CharacterStatusCard
        v-for="item in statusList"
        :key="item.id"
        :item="item"
      />
    </div>
  </section>
</template>

<script setup>
import { ref, watch } from "vue";
import axios from "../utils/axios";
import { characterStatusListFromResponse } from "../utils/characterIssuesView";
import CharacterStatusCard from "./characters/CharacterStatusCard.vue";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const statusList = ref([]);
const loading = ref(false);
const error = ref("");

async function fetchStatus() {
  if (!props.novelId) {
    statusList.value = [];
    return;
  }
  loading.value = true;
  error.value = "";
  try {
    const { data } = await axios.get(`/characters/status/${props.novelId}`);
    if (data.success) {
      statusList.value = characterStatusListFromResponse(data);
    }
  } catch (err) {
    error.value = "加载状态失败";
    // eslint-disable-next-line no-console
    console.error("状态加载失败:", err);
  } finally {
    loading.value = false;
  }
}

watch(() => props.novelId, fetchStatus, { immediate: true });
</script>

<style scoped>
.character-status-cards {
  margin-top: 20px;
  padding: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.14);
}

.status-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
}

.status-title {
  margin: 0;
  color: var(--gold-accent);
  font-size: 15px;
}

.status-hint {
  color: var(--ink-light);
  font-size: 12px;
}

.status-loading,
.status-empty,
.status-error {
  padding: 16px;
  text-align: center;
  color: var(--ink-light);
  font-size: 13px;
}

.status-error {
  color: var(--cinnabar-light);
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 10px;
}
</style>
