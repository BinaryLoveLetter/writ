<template>
  <section
    v-if="chapterId"
    class="evidence-chain"
    data-testid="evidence-chain-panel"
    aria-label="章节版本证据链"
  >
    <div class="evidence-header">
      <div>
        <h3>版本证据</h3>
        <p>确认候选稿、审核稿和正式正文之间的对应关系。</p>
      </div>
      <button
        class="btn-gothic btn-small"
        data-testid="evidence-chain-refresh"
        :disabled="loading"
        @click="loadChain"
      >
        {{ loading ? "刷新中..." : "刷新" }}
      </button>
    </div>

    <div v-if="loading" class="evidence-empty">正在加载版本证据...</div>
    <div v-else-if="error" class="evidence-error">{{ error }}</div>
    <div v-else-if="!chain" class="evidence-empty">暂无版本证据。</div>

    <template v-else>
      <div class="evidence-summary">
        <span :class="['status-badge', chain.status]">{{ statusLabel }}</span>
        <span>{{ artifacts.length }} 个版本</span>
        <span v-if="chain.has_manuscript">已保存正文</span>
        <span v-else>尚未保存正文</span>
      </div>

      <ol class="evidence-list">
        <li v-for="artifact in artifacts" :key="artifact.id">
          <div class="artifact-title">
            <strong>{{ typeLabel(artifact.artifact_type) }}</strong>
            <span>{{ artifact.status }}</span>
          </div>
          <code>{{ artifact.content_sha256.slice(0, 16) }}...</code>
          <small>{{ artifact.created_at }}</small>
        </li>
      </ol>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue";
import axios from "../../utils/axios";

const props = defineProps({
  chapterId: { type: [String, Number], default: "" },
});

const chain = ref(null);
const artifacts = computed(() =>
  Array.isArray(chain.value?.artifacts) ? chain.value.artifacts : [],
);
const loading = ref(false);
const error = ref("");

const statusLabel = computed(() => {
  if (chain.value?.status === "linked") return "证据链完整";
  if (chain.value?.status === "missing") return "暂无证据";
  return "证据链待补全";
});

function typeLabel(type) {
  return (
    {
      plan: "生成计划",
      candidate: "AI 候选稿",
      reviewed_candidate: "审核后候选稿",
      revision_candidate: "修订候选稿",
      manuscript: "正式正文",
      archived: "归档版本",
    }[type] || type
  );
}

async function loadChain() {
  if (!props.chapterId) return;
  loading.value = true;
  error.value = "";
  try {
    const response = await axios.get(
      `/chapters/detail/${props.chapterId}/evidence-chain`,
      { silent: true },
    );
    chain.value = response.data?.data || response.data || null;
  } catch {
    error.value = "版本证据加载失败";
    chain.value = null;
  } finally {
    loading.value = false;
  }
}

watch(() => props.chapterId, loadChain);
onMounted(loadChain);
</script>

<style scoped>
.evidence-chain {
  margin: 12px 0;
  padding: 16px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
}
.evidence-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: start;
  margin-bottom: 12px;
}
.evidence-header h3 {
  margin: 0 0 3px;
  color: var(--cinnabar);
}
.evidence-header p,
.evidence-list small {
  margin: 0;
  color: var(--ink-light);
}
.evidence-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 10px;
  color: var(--gold-light);
  font-size: 12px;
}
.evidence-list {
  display: grid;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.evidence-list li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 4px 12px;
  padding: 8px 10px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
}
.artifact-title {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}
.evidence-list code,
.evidence-list small {
  color: var(--ink-light);
  font-size: 11px;
}
.evidence-empty,
.evidence-error {
  padding: 12px;
  color: var(--ink-light);
  text-align: center;
}
.evidence-error {
  color: #ffb4b4;
}
.status-badge {
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(212, 168, 67, 0.16);
}
.status-badge.linked {
  color: #a5d6a7;
}
</style>
