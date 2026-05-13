<template>
  <section
    class="next-best-actions gothic-card"
    data-testid="next-best-action-panel"
    aria-label="下一步创作动作"
  >
    <div class="action-header">
      <div>
        <h3 class="cinnabar-text">下一步创作动作</h3>
        <p>按发布阻断、生成进度、章节问题和校准状态排序</p>
      </div>
      <button
        class="btn-gothic btn-small"
        data-testid="next-action-refresh"
        :disabled="loading"
        @click="loadActions"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading && actions.length === 0" class="action-empty">
      正在计算下一步动作...
    </div>
    <div v-else-if="actions.length === 0" class="action-empty">
      暂无推荐动作。
    </div>

    <div v-else class="action-list">
      <button
        v-for="action in actions"
        :key="`${action.type}-${action.chapter_number || 'all'}`"
        class="action-row"
        :class="action.priority"
        @click="handleAction(action)"
      >
        <div>
          <div class="action-title-line">
            <span class="priority-badge">{{
              priorityText(action.priority)
            }}</span>
            <strong>{{ action.label }}</strong>
            <span v-if="action.llm_calls" class="live-badge">会调用 LLM</span>
          </div>
          <p>{{ action.description }}</p>
        </div>
        <span class="action-arrow">→</span>
      </button>
    </div>
  </section>
</template>

<script setup>
import { onMounted, ref, watch } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

const props = defineProps({
  novelId: { type: String, default: "" },
});

const emit = defineEmits([
  "open-chapter",
  "open-readiness",
  "open-generator",
  "open-export",
]);

const loading = ref(false);
const actions = ref([]);

function priorityText(priority) {
  return { high: "优先", medium: "建议", low: "可选" }[priority] || "建议";
}

function handleAction(action) {
  if (action.type === "chapter_intervention" && action.chapter_number) {
    emit("open-chapter", action.chapter_number);
    return;
  }
  if (action.type === "continue_generation") {
    emit("open-generator");
    return;
  }
  if (action.type === "publish_export") {
    emit("open-export");
    return;
  }
  emit("open-readiness");
}

async function loadActions() {
  if (!props.novelId) return;
  loading.value = true;
  try {
    const res = await axios.get(`/novels/${props.novelId}/next-actions`);
    const data = res.data.data || res.data;
    actions.value = data.actions || [];
  } catch (error) {
    showToast("下一步动作加载失败", "warning");
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.novelId,
  () => {
    actions.value = [];
    loadActions();
  },
);

onMounted(() => {
  loadActions();
});
</script>

<style scoped>
.next-best-actions {
  margin: 20px 0;
  padding: 22px;
}
.action-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.action-header h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
}
.action-header p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
}
.action-empty {
  padding: 22px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
.action-list {
  display: grid;
  gap: 10px;
}
.action-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
  align-items: center;
  text-align: left;
  padding: 13px 14px;
  color: var(--paper-white);
  border: 1px solid var(--border-ink);
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
  cursor: pointer;
}
.action-row.high {
  border-left-color: #ef5350;
}
.action-row.medium {
  border-left-color: #ffc107;
}
.action-row.low {
  border-left-color: #4caf50;
}
.action-row:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.08);
}
.action-title-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.action-title-line strong {
  color: var(--paper-white);
}
.priority-badge,
.live-badge {
  padding: 2px 8px;
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.16);
  font-size: 12px;
}
.live-badge {
  color: #ffc107;
  background: rgba(255, 193, 7, 0.1);
  border: 1px solid rgba(255, 193, 7, 0.3);
}
.action-row p {
  margin: 0;
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.5;
}
.action-arrow {
  color: var(--gold-light);
  font-size: 18px;
}
.btn-small {
  padding: 7px 12px;
  font-size: 13px;
}
.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 760px) {
  .action-header,
  .action-row {
    grid-template-columns: 1fr;
  }
  .action-header {
    align-items: flex-start;
  }
}
</style>
