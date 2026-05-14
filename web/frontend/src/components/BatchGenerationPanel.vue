<template>
  <section
    class="batch-generation-panel gothic-card"
    data-testid="batch-generation-panel"
    aria-label="批量生成面板"
  >
    <div class="batch-header">
      <div>
        <h3 class="cinnabar-text">批量生成</h3>
        <p>创建批次，一次生成多本小说</p>
      </div>
      <div class="batch-header-actions">
        <button
          v-if="currentBatch"
          class="btn-gothic btn-small"
          data-testid="batch-back-to-list"
          @click="goBackToList"
        >
          返回列表
        </button>
        <button
          class="btn-gothic btn-small"
          :disabled="loading"
          data-testid="batch-refresh"
          @click="currentBatch ? loadBatch(currentBatch.batch_id) : loadBatches()"
        >
          {{ loading ? "加载中..." : "刷新" }}
        </button>
      </div>
    </div>

    <div
      v-if="!currentBatch"
      class="batch-list-view"
      data-testid="batch-list"
    >
      <button
        class="btn-gothic btn-primary"
        data-testid="batch-create-new"
        @click="showCreateForm = true"
      >
        新建批次
      </button>

      <div v-if="batches.length === 0 && !loading" class="batch-empty">
        暂无批次。点击"新建批次"开始批量生成。
      </div>

      <div v-for="batch in batches" :key="batch.batch_id" class="batch-card">
        <div class="batch-card-header">
          <div>
            <strong data-testid="batch-name">{{ batch.name || '未命名批次' }}</strong>
            <span class="batch-status-tag" :class="batch.status">
              {{ STATUS_LABELS[batch.status] || batch.status }}
            </span>
          </div>
          <span class="batch-time">{{ formatTime(batch.created_at) }}</span>
        </div>
        <div class="batch-card-progress">
          <div class="batch-progress-bar">
            <div
              class="batch-progress-fill"
              :style="{ width: batchProgressPercent(batch) + '%' }"
              :class="batchProgressClass(batch)"
            ></div>
          </div>
          <span class="batch-progress-text">
            {{ batch.completed_items }}/{{ batch.total_items }} 完成
            <template v-if="batch.failed_items">，{{ batch.failed_items }} 失败</template>
          </span>
        </div>
        <div class="batch-card-actions">
          <button
            class="btn-gothic btn-small"
            data-testid="batch-view-detail"
            @click="loadBatch(batch.batch_id)"
          >
            查看详情
          </button>
        </div>
      </div>

      <div v-if="showCreateForm" class="batch-create-form gothic-card">
        <h4>新建批次</h4>
        <div class="form-row">
          <label>批次名称</label>
          <input
            v-model="newBatchName"
            class="gothic-input"
            placeholder="例如: 第一卷批量生成"
            data-testid="batch-name-input"
          />
        </div>

        <div class="form-row">
          <label>选择小说</label>
          <div class="novel-select-list">
            <label
              v-for="novel in availableNovels"
              :key="novel.id"
              class="novel-select-item"
            >
              <input
                type="checkbox"
                :value="novel.id"
                :checked="selectedNovelIds.includes(novel.id)"
                @change="toggleNovelSelection(novel.id)"
              />
              <span>{{ novel.title }}</span>
              <small>{{ novel.chapter_count || 0 }}章</small>
            </label>
          </div>
          <div v-if="availableNovels.length === 0" class="form-hint">
            暂无可用小说，请先在"小说管理"中创建。
          </div>
        </div>

        <div
          v-for="nid in selectedNovelIds"
          :key="'cfg-' + nid"
          class="form-row novel-config"
        >
          <label>{{ getNovelName(nid) }} 配置</label>
          <div class="config-row">
            <select
              :value="itemConfigs[nid]?.scale || 'short_story'"
              class="gothic-select"
              @change="applyPreset(nid, $event.target.value)"
            >
              <option
                v-for="preset in SCALE_PRESETS"
                :key="preset.value"
                :value="preset.value"
              >
                {{ preset.label }} — {{ preset.detail }}
              </option>
            </select>
          </div>
          <div class="config-row config-numbers">
            <label>
              章节数
              <input
                type="number"
                class="gothic-input config-number"
                min="1"
                max="500"
                :value="itemConfigs[nid]?.total_chapters || 67"
                @input="setConfig(nid, 'total_chapters', parseInt($event.target.value) || 67)"
              />
            </label>
            <label>
              章节长度
              <input
                type="number"
                class="gothic-input config-number"
                min="1000"
                max="8000"
                step="500"
                :value="itemConfigs[nid]?.chapter_length || 3000"
                @input="setConfig(nid, 'chapter_length', parseInt($event.target.value) || 3000)"
              />
            </label>
            <label>
              超时(秒)
              <input
                type="number"
                class="gothic-input config-number"
                min="60"
                max="3600"
                :value="itemConfigs[nid]?.chapter_timeout_seconds || 600"
                @input="setConfig(nid, 'chapter_timeout_seconds', parseInt($event.target.value) || 600)"
              />
            </label>
          </div>
        </div>

        <div class="batch-estimate" v-if="selectedNovelIds.length > 0">
          预计章节数: {{ estimatedChapterCount }} 章
        </div>

        <div class="form-actions">
          <button
            class="btn-gothic btn-small"
            data-testid="batch-cancel-create"
            @click="showCreateForm = false"
          >
            取消
          </button>
          <button
            class="btn-gothic btn-primary btn-small"
            :disabled="selectedNovelIds.length === 0 || loading"
            data-testid="batch-submit-create"
            @click="submitCreateBatch"
          >
            {{ loading ? "创建中..." : "创建批次" }}
          </button>
        </div>
      </div>
    </div>

    <div v-else class="batch-detail-view" data-testid="batch-detail">
      <div class="batch-detail-header">
        <div>
          <h4>{{ currentBatch.name || '未命名批次' }}</h4>
          <span class="batch-status-tag" :class="currentBatch.status">
            {{ STATUS_LABELS[currentBatch.status] || currentBatch.status }}
          </span>
        </div>
        <span class="batch-time">{{ formatTime(currentBatch.created_at) }}</span>
      </div>

      <div class="batch-overview">
        <div class="overview-item">
          <strong data-testid="batch-total">{{ batchOverview?.total || 0 }}</strong>
          <span>总数</span>
        </div>
        <div class="overview-item">
          <strong data-testid="batch-running">{{ batchOverview?.running || 0 }}</strong>
          <span>运行中</span>
        </div>
        <div class="overview-item">
          <strong data-testid="batch-completed">{{ batchOverview?.completed || 0 }}</strong>
          <span>已完成</span>
        </div>
        <div class="overview-item">
          <strong data-testid="batch-failed">{{ batchOverview?.failed || 0 }}</strong>
          <span>失败</span>
        </div>
        <div class="overview-item">
          <strong data-testid="batch-estimated-calls">{{ estimatedCallCount }}</strong>
          <span>预计调用</span>
        </div>
      </div>

      <div class="batch-controls">
        <button
          v-if="canStart"
          class="btn-gothic btn-primary btn-small"
          data-testid="batch-btn-start"
          @click="handleStart"
        >
          启动
        </button>
        <button
          v-if="canPause"
          class="btn-gothic btn-small"
          data-testid="batch-btn-pause"
          @click="handlePause"
        >
          暂停
        </button>
        <button
          v-if="batchStatus === 'paused'"
          class="btn-gothic btn-primary btn-small"
          data-testid="batch-btn-resume"
          @click="handleResume"
        >
          继续
        </button>
        <button
          v-if="canCancel"
          class="btn-gothic btn-small btn-danger"
          data-testid="batch-btn-cancel"
          @click="handleCancel"
        >
          取消
        </button>
        <button
          v-if="canRetry && batchStatus !== 'running'"
          class="btn-gothic btn-small"
          data-testid="batch-btn-retry"
          @click="handleRetry"
        >
          重试失败
        </button>
      </div>

      <div v-if="batchItems.length > 0" class="batch-items">
        <div
          v-for="item in batchItems"
          :key="item.item_id"
          class="batch-item-card"
          :class="item.status"
        >
          <div class="item-header">
            <strong>{{ getNovelName(item.novel_id) }}</strong>
            <span class="item-status" :class="item.status">
              {{ ITEM_STATUS_LABELS[item.status] || item.status }}
            </span>
          </div>
          <div class="item-meta">
            <span>{{ item.completed_chapter_count || 0 }}/{{ item.config?.total_chapters || '-' }} 章</span>
            <span v-if="item.failed_chapter_count">失败 {{ item.failed_chapter_count }}</span>
            <span v-if="item.publish_readiness_score !== undefined && item.publish_readiness_score !== null">
              就绪 {{ item.publish_readiness_score }}%
            </span>
            <span v-if="item.export_status">{{ item.export_status }}</span>
          </div>
          <div
            v-if="item.error_summary"
            class="item-error"
          >
            {{ item.error_summary }}
          </div>
        </div>
      </div>
      <div v-else class="batch-empty">
        批次中暂无作品。
      </div>

      <details class="batch-events" v-if="batchEvents.length > 0">
        <summary>事件日志 ({{ batchEvents.length }})</summary>
        <div class="event-list">
          <div
            v-for="event in batchEvents"
            :key="event.id"
            class="event-item"
            :class="event.severity"
          >
            <span class="event-time">{{ formatTime(event.created_at) }}</span>
            <span class="event-type">{{ event.event_type }}</span>
            <span class="event-msg">{{ event.message }}</span>
          </div>
        </div>
      </details>

      <div
        v-if="readinessSummary"
        class="readiness-summary gothic-card"
        data-testid="batch-readiness-summary"
      >
        <h4>发布就绪汇总</h4>
        <div class="readiness-stats">
          <div class="readiness-stat">
            <strong data-testid="summary-publishable">{{ readinessSummary.publishable }}</strong>
            <span>可发布</span>
          </div>
          <div class="readiness-stat warning">
            <strong data-testid="summary-warnings">{{ readinessSummary.with_warnings }}</strong>
            <span>有 Warning</span>
          </div>
          <div class="readiness-stat blocker">
            <strong data-testid="summary-blockers">{{ readinessSummary.with_blockers }}</strong>
            <span>有 Blocker</span>
          </div>
          <div class="readiness-stat failed">
            <strong data-testid="summary-failed">{{ readinessSummary.failed }}</strong>
            <span>失败</span>
          </div>
          <div class="readiness-stat" v-if="readinessSummary.average_score !== null">
            <strong data-testid="summary-avg-score">{{ readinessSummary.average_score }}</strong>
            <span>平均分</span>
          </div>
        </div>
        <div
          v-if="readinessSummary.next_actions && readinessSummary.next_actions.length > 0"
          class="readiness-actions"
        >
          <h5>下一步操作</h5>
          <div class="action-buttons">
            <button
              v-for="action in readinessSummary.next_actions"
              :key="action.action"
              class="btn-gothic btn-small"
              :data-testid="'action-' + action.action"
              @click="handleReadinessAction(action)"
            >
              {{ action.label }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from "vue";
import { useBatchGeneration } from "../composables/useBatchGeneration";
import axios from "../utils/axios";

const {
  batches,
  currentBatch,
  batchItems,
  batchEvents,
  readinessSummary,
  loading,
  batchStatus,
  batchOverview,
  estimatedCallCount,
  canStart,
  canPause,
  canCancel,
  canRetry,
  SCALE_PRESETS,
  PRESET_CONFIGS,
  STATUS_LABELS,
  ITEM_STATUS_LABELS,
  fetchBatches,
  fetchBatch,
  createBatch,
  startBatch,
  pauseBatch,
  resumeBatch,
  cancelBatch,
  retryFailed,
  startPolling,
  stopPolling,
  fetchReadinessSummary,
} = useBatchGeneration();

const showCreateForm = ref(false);
const newBatchName = ref("");
const availableNovels = ref([]);
const selectedNovelIds = ref([]);
const itemConfigs = ref({});

const estimatedChapterCount = computed(() => {
  let total = 0;
  selectedNovelIds.value.forEach((nid) => {
    const cfg = itemConfigs.value[nid] || {};
    total += cfg.total_chapters || 67;
  });
  return total;
});

async function loadBatches() {
  await fetchBatches();
}

async function loadBatch(batchId) {
  await fetchBatch(batchId);
  await fetchReadinessSummary(batchId);
  if (
    currentBatch.value &&
    ["running", "paused"].includes(currentBatch.value.status)
  ) {
    startPolling(batchId);
  }
}

function goBackToList() {
  stopPolling();
  currentBatch.value = null;
  loadBatches();
}

async function loadNovels() {
  try {
    const r = await axios.get("/novels");
    if (r.data?.data) {
      availableNovels.value = r.data.data;
    }
  } catch (err) {
    console.error("加载小说列表失败:", err);
  }
}

function getNovelName(novelId) {
  const novel = availableNovels.value.find((n) => n.id === novelId);
  return novel?.title || novelId;
}

function toggleNovelSelection(novelId) {
  const idx = selectedNovelIds.value.indexOf(novelId);
  if (idx >= 0) {
    selectedNovelIds.value.splice(idx, 1);
  } else {
    selectedNovelIds.value.push(novelId);
    if (!itemConfigs.value[novelId]) {
      itemConfigs.value[novelId] = {
        scale: "short_story",
        total_chapters: 67,
        chapter_length: 3000,
        checkpoint_interval: 1,
        chapter_timeout_seconds: 600,
      };
    }
  }
}

function applyPreset(novelId, scale) {
  const preset = PRESET_CONFIGS[scale];
  if (preset) {
    itemConfigs.value[novelId] = {
      ...itemConfigs.value[novelId],
      scale,
      total_chapters: preset.total_chapters,
      chapter_length: preset.chapter_length,
    };
  }
}

function setConfig(novelId, key, value) {
  if (!itemConfigs.value[novelId]) {
    itemConfigs.value[novelId] = {};
  }
  itemConfigs.value[novelId][key] = value;
}

async function submitCreateBatch() {
  const items = selectedNovelIds.value.map((nid) => ({
    novel_id: nid,
    ...itemConfigs.value[nid],
  }));
  const batch = await createBatch(newBatchName.value || "批次", items);
  if (batch) {
    showCreateForm.value = false;
    newBatchName.value = "";
    selectedNovelIds.value = [];
    itemConfigs.value = {};
  }
}

async function handleStart() {
  if (currentBatch.value) {
    await startBatch(currentBatch.value.batch_id);
  }
}

async function handlePause() {
  if (currentBatch.value) {
    await pauseBatch(currentBatch.value.batch_id);
  }
}

async function handleResume() {
  if (currentBatch.value) {
    await resumeBatch(currentBatch.value.batch_id);
  }
}

async function handleCancel() {
  if (currentBatch.value) {
    await cancelBatch(currentBatch.value.batch_id);
  }
}

async function handleRetry() {
  if (currentBatch.value) {
    await retryFailed(currentBatch.value.batch_id);
  }
}

function batchProgressPercent(batch) {
  if (!batch.total_items || batch.total_items === 0) return 0;
  return Math.round((batch.completed_items / batch.total_items) * 100);
}

function batchProgressClass(batch) {
  if (batch.status === "failed") return "error";
  if (batch.status === "completed_with_issues") return "warning";
  if (batch.status === "completed") return "success";
  return "";
}

function formatTime(timestamp) {
  if (!timestamp) return "";
  try {
    const d = new Date(timestamp);
    if (isNaN(d.getTime())) return timestamp;
    return d.toLocaleString("zh-CN", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return timestamp;
  }
}

function handleReadinessAction(action) {
  if (action.action === "retry_failed" && currentBatch.value) {
    handleRetry();
  } else if (action.action === "export_all_passed" && action.novel_ids?.length > 0) {
    for (const nid of action.novel_ids) {
      window.open(`/novels/${nid}`, "_blank");
    }
  } else if (
    (action.action === "view_warnings" || action.action === "view_blockers") &&
    action.novel_ids?.length > 0
  ) {
    window.open(`/novels/${action.novel_ids[0]}`, "_blank");
  }
}

onMounted(async () => {
  await loadNovels();
  await loadBatches();
});

onUnmounted(() => {
  stopPolling();
});
</script>

<style scoped>
.batch-generation-panel {
  padding: 1.25rem;
}

.batch-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
}

.batch-header h3 {
  margin: 0 0 0.25rem;
}

.batch-header p {
  margin: 0;
  color: var(--color-muted, #888);
  font-size: 0.85rem;
}

.batch-header-actions {
  display: flex;
  gap: 0.5rem;
}

.batch-list-view {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.batch-empty {
  text-align: center;
  padding: 1.5rem;
  color: var(--color-muted, #888);
  font-size: 0.9rem;
}

.batch-card {
  border: 1px solid var(--color-border, #444);
  border-radius: 6px;
  padding: 0.75rem;
}

.batch-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.batch-card-header strong {
  margin-right: 0.5rem;
}

.batch-time {
  font-size: 0.75rem;
  color: var(--color-muted, #888);
}

.batch-status-tag {
  display: inline-block;
  padding: 0.15rem 0.5rem;
  border-radius: 3px;
  font-size: 0.75rem;
  font-weight: 600;
}

.batch-status-tag.pending { background: #3a3a3a; color: #aaa; }
.batch-status-tag.running { background: #1a3a5c; color: #5ba0d0; }
.batch-status-tag.paused { background: #3a3a1a; color: #d0c050; }
.batch-status-tag.completed { background: #1a3a1a; color: #50c050; }
.batch-status-tag.completed_with_issues { background: #3a2a1a; color: #d09050; }
.batch-status-tag.failed { background: #3a1a1a; color: #d05050; }
.batch-status-tag.cancelled { background: #2a2a2a; color: #888; }
.batch-status-tag.cancelling { background: #2a2a2a; color: #d09050; }

.batch-card-progress {
  margin-bottom: 0.5rem;
}

.batch-progress-bar {
  height: 6px;
  background: #333;
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 0.25rem;
}

.batch-progress-fill {
  height: 100%;
  background: #5ba0d0;
  transition: width 0.3s;
}

.batch-progress-fill.success { background: #50c050; }
.batch-progress-fill.warning { background: #d09050; }
.batch-progress-fill.error { background: #d05050; }

.batch-progress-text {
  font-size: 0.8rem;
  color: var(--color-muted, #888);
}

.batch-card-actions {
  display: flex;
  gap: 0.5rem;
}

.batch-create-form {
  padding: 1rem;
  margin-top: 0.5rem;
}

.batch-create-form h4 {
  margin: 0 0 0.75rem;
}

.form-row {
  margin-bottom: 0.75rem;
}

.form-row label {
  display: block;
  font-size: 0.85rem;
  margin-bottom: 0.25rem;
  color: var(--color-muted, #888);
}

.novel-select-list {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  max-height: 200px;
  overflow-y: auto;
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.5rem;
}

.novel-select-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  padding: 0.25rem 0;
}

.novel-select-item small {
  margin-left: auto;
  color: var(--color-muted, #888);
}

.form-hint {
  font-size: 0.8rem;
  color: var(--color-muted, #888);
  padding: 0.5rem 0;
}

.novel-config {
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.5rem;
}

.config-row {
  margin-bottom: 0.4rem;
}

.config-numbers {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.config-numbers label {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  font-size: 0.8rem;
}

.config-number {
  width: 80px;
}

.batch-estimate {
  font-size: 0.85rem;
  color: var(--color-muted, #888);
  margin-bottom: 0.75rem;
}

.form-actions {
  display: flex;
  gap: 0.5rem;
  justify-content: flex-end;
}

.batch-detail-view {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.batch-detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.batch-detail-header h4 {
  margin: 0 0.5rem 0 0;
  display: inline;
}

.batch-overview {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.75rem;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 6px;
}

.overview-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 60px;
}

.overview-item strong {
  font-size: 1.2rem;
}

.overview-item span {
  font-size: 0.75rem;
  color: var(--color-muted, #888);
}

.batch-controls {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.batch-items {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.batch-item-card {
  border: 1px solid var(--color-border, #444);
  border-radius: 4px;
  padding: 0.6rem 0.75rem;
}

.batch-item-card.running {
  border-color: #5ba0d0;
}

.batch-item-card.failed {
  border-color: #d05050;
  background: rgba(208, 80, 80, 0.05);
}

.batch-item-card.completed {
  border-color: #50c050;
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.35rem;
}

.item-status {
  font-size: 0.75rem;
  padding: 0.1rem 0.4rem;
  border-radius: 3px;
  font-weight: 600;
}

.item-status.pending { background: #333; color: #aaa; }
.item-status.running { background: #1a3a5c; color: #5ba0d0; }
.item-status.completed { background: #1a3a1a; color: #50c050; }
.item-status.completed_with_issues { background: #3a2a1a; color: #d09050; }
.item-status.failed { background: #3a1a1a; color: #d05050; }
.item-status.paused { background: #3a3a1a; color: #d0c050; }
.item-status.cancelled { background: #2a2a2a; color: #888; }

.item-meta {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  font-size: 0.8rem;
  color: var(--color-muted, #888);
}

.item-error {
  margin-top: 0.35rem;
  padding: 0.3rem 0.5rem;
  background: rgba(208, 80, 80, 0.08);
  border-radius: 3px;
  font-size: 0.8rem;
  color: #d05050;
}

.batch-events {
  margin-top: 0.5rem;
}

.batch-events summary {
  cursor: pointer;
  font-size: 0.85rem;
  color: var(--color-muted, #888);
}

.event-list {
  max-height: 200px;
  overflow-y: auto;
  margin-top: 0.5rem;
}

.event-item {
  display: flex;
  gap: 0.5rem;
  padding: 0.2rem 0;
  font-size: 0.78rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
}

.event-item.error .event-msg { color: #d05050; }
.event-item.warning .event-msg { color: #d09050; }

.event-time {
  color: var(--color-muted, #888);
  min-width: 80px;
}

.event-type {
  color: var(--color-muted, #888);
  min-width: 100px;
}

.event-msg {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.readiness-summary {
  padding: 0.75rem;
  margin-top: 0.5rem;
}

.readiness-summary h4 {
  margin: 0 0 0.5rem;
}

.readiness-stats {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  margin-bottom: 0.75rem;
}

.readiness-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 55px;
  padding: 0.4rem;
  border-radius: 4px;
  background: rgba(80, 192, 80, 0.08);
}

.readiness-stat strong {
  font-size: 1.1rem;
  color: #50c050;
}

.readiness-stat span {
  font-size: 0.75rem;
  color: var(--color-muted, #888);
}

.readiness-stat.warning {
  background: rgba(208, 144, 80, 0.08);
}

.readiness-stat.warning strong {
  color: #d09050;
}

.readiness-stat.blocker {
  background: rgba(208, 80, 80, 0.08);
}

.readiness-stat.blocker strong {
  color: #d05050;
}

.readiness-stat.failed {
  background: rgba(208, 80, 80, 0.12);
}

.readiness-stat.failed strong {
  color: #d05050;
}

.readiness-actions h5 {
  margin: 0 0 0.4rem;
  font-size: 0.85rem;
  color: var(--color-muted, #888);
}

.action-buttons {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

@media (max-width: 640px) {
  .batch-overview {
    gap: 0.5rem;
  }

  .overview-item {
    min-width: 50px;
  }

  .config-numbers {
    flex-direction: column;
  }

  .event-item {
    flex-direction: column;
    gap: 0.1rem;
  }

  .event-time, .event-type {
    min-width: unset;
  }
}
</style>