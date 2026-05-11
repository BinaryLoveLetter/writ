<template>
  <section class="product-workspace gothic-card" data-testid="product-workspace" aria-label="Web 创作工作台">
    <div class="workspace-header">
      <div>
        <h3 class="cinnabar-text">Web 创作工作台</h3>
        <p>作品、生成任务、发布检查和下一步动作</p>
      </div>
      <button class="btn-gothic btn-small" data-testid="workspace-refresh" @click="refreshWorkspace" :disabled="loading">
        {{ loading ? '刷新中...' : '刷新' }}
      </button>
    </div>

    <div v-if="novels.length === 0" class="workspace-empty">
      暂无作品。创建书卷后，工作台会显示任务、发布检查和导出入口。
    </div>

    <template v-else>
      <div class="workspace-grid">
        <div class="novel-focus">
          <div class="focus-title-row">
            <span class="focus-label">当前作品</span>
            <select v-model="selectedNovelId" data-testid="workspace-novel-select" @change="loadReadiness">
              <option v-for="novel in novels" :key="novel.id" :value="novel.id">
                {{ novel.title }}
              </option>
            </select>
          </div>

          <div v-if="selectedNovel" class="focus-summary">
            <h4>{{ selectedNovel.title }}</h4>
            <div class="focus-meta">
              <span>{{ selectedNovel.genre || '未分类' }}</span>
              <span>{{ selectedNovel.chapter_count || 0 }} 章</span>
              <span>{{ formatWords(selectedNovel.total_words || 0) }}</span>
            </div>
          </div>

          <div class="workspace-actions">
            <button class="btn-gothic btn-small btn-primary" data-testid="workspace-open-novel" @click="$emit('open-novel', selectedNovelId)">
              打开作品
            </button>
            <button class="btn-gothic btn-small" data-testid="workspace-open-editor" @click="$emit('open-editor', selectedNovelId)">
              继续编辑
            </button>
            <button class="btn-gothic btn-small" data-testid="workspace-start-generation" @click="$emit('start-generation', selectedNovelId)">
              一键生成
            </button>
          </div>
        </div>

        <div class="readiness-focus">
          <span class="focus-label">发布状态</span>
          <div v-if="readinessLoading" class="metric-muted">检查中...</div>
          <div v-else-if="readiness" class="readiness-metric" :class="{ passed: readiness.passed }" data-testid="workspace-readiness">
            <strong>{{ readiness.score ?? 0 }}</strong>
            <span>{{ readiness.passed ? '已通过' : '未通过' }}</span>
            <small>{{ readiness.summary?.blockers || 0 }} 阻断 / {{ readiness.summary?.warnings || 0 }} 警告</small>
          </div>
          <div v-else class="metric-muted">暂无发布检查数据</div>
        </div>

        <div class="task-focus">
          <span class="focus-label">任务状态</span>
          <div class="task-metrics">
            <div>
              <strong>{{ activeTaskCount }}</strong>
              <span>进行中</span>
            </div>
            <div>
              <strong>{{ checkpointCount }}</strong>
              <span>可恢复</span>
            </div>
            <div>
              <strong>{{ failedTaskCount }}</strong>
              <span>异常</span>
            </div>
          </div>
          <p class="task-hint">{{ taskHint }}</p>
        </div>
      </div>

      <div class="next-actions" data-testid="workspace-next-actions">
        <button
          v-for="action in nextActions"
          :key="action.type"
          class="next-action"
          @click="$emit(action.event, selectedNovelId)"
        >
          <span>{{ action.label }}</span>
          <small>{{ action.description }}</small>
        </button>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import axios from '../utils/axios'
import { showToast } from '../utils/toast'

const props = defineProps({
  novels: { type: Array, default: () => [] },
})

defineEmits(['open-novel', 'open-editor', 'start-generation', 'open-readiness', 'open-tasks', 'open-export'])

const selectedNovelId = ref('')
const tasks = ref([])
const checkpoints = ref([])
const readiness = ref(null)
const loading = ref(false)
const readinessLoading = ref(false)

const selectedNovel = computed(() =>
  props.novels.find(novel => novel.id === selectedNovelId.value) || props.novels[0] || null
)

const selectedTasks = computed(() =>
  tasks.value.filter(task => !selectedNovelId.value || !task.novel_id || task.novel_id === selectedNovelId.value)
)

const selectedCheckpoints = computed(() =>
  checkpoints.value.filter(checkpoint => !selectedNovelId.value || checkpoint.novel_id === selectedNovelId.value)
)

const activeTaskCount = computed(() =>
  selectedTasks.value.filter(task => ['running', 'pending', 'paused'].includes(task.status) && !task.is_done).length
)

const failedTaskCount = computed(() =>
  selectedTasks.value.filter(task => ['failed', 'cancelled', 'completed_with_issues'].includes(task.status)).length
)

const checkpointCount = computed(() => selectedCheckpoints.value.length)

const taskHint = computed(() => {
  if (activeTaskCount.value > 0) return '有后台任务需要关注，可进入作品详情处理暂停、继续、取消或修订恢复。'
  if (checkpointCount.value > 0) return '存在可恢复断点，建议优先恢复后再继续生成。'
  if (failedTaskCount.value > 0) return '存在异常任务，建议查看失败章节、修订批次和任务日志。'
  return '当前作品暂无后台任务风险。'
})

const nextActions = computed(() => {
  const actions = [
    {
      type: 'tasks',
      event: 'open-tasks',
      label: checkpointCount.value > 0 ? '恢复断点' : '查看任务',
      description: checkpointCount.value > 0 ? '继续未完成生成' : '检查生成与修订状态',
    },
    {
      type: 'readiness',
      event: 'open-readiness',
      label: readiness.value?.passed ? '复核发布' : '运行发布检查',
      description: readiness.value?.passed ? '查看导出前结果' : '定位阻断项',
    },
    {
      type: 'export',
      event: 'open-export',
      label: '发布导出',
      description: '通过发布门槛后下载成稿',
    },
  ]
  return actions
})

function formatWords(value) {
  const words = Number(value || 0)
  if (words >= 10000) return `${(words / 10000).toFixed(1)} 万字`
  return `${words.toLocaleString()} 字`
}

async function loadReadiness() {
  if (!selectedNovelId.value) return
  readinessLoading.value = true
  readiness.value = null
  try {
    const res = await axios.get(`/novels/${selectedNovelId.value}/publish-readiness`, { silent: true })
    readiness.value = res.data.data || res.data
  } catch (error) {
    readiness.value = null
  } finally {
    readinessLoading.value = false
  }
}

async function refreshWorkspace() {
  loading.value = true
  try {
    const [taskRes, checkpointRes] = await Promise.all([
      axios.get('/generator/task-snapshots', { silent: true }),
      axios.get('/generator/checkpoints', { silent: true }),
    ])
    tasks.value = normalizeTasksPayload(taskRes.data.data || [])
    checkpoints.value = checkpointRes.data.data || []
    await loadReadiness()
  } catch (error) {
    showToast('工作台刷新失败', 'warning')
  } finally {
    loading.value = false
  }
}

function normalizeTasksPayload(payload) {
  const rawTasks = Array.isArray(payload) ? payload : (payload?.items || [])
  return rawTasks.map(task => ({
    ...task,
    is_done: task.is_done ?? task.is_terminal,
  }))
}

watch(() => props.novels, novels => {
  if (!selectedNovelId.value && novels.length > 0) {
    selectedNovelId.value = novels[0].id
    refreshWorkspace()
  }
}, { immediate: true })
</script>

<style scoped>
.product-workspace { margin-bottom: 24px; padding: 22px; }
.workspace-header { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 16px; }
.workspace-header h3 { margin: 0 0 4px 0; font-size: 18px; }
.workspace-header p { margin: 0; color: var(--ink-light); font-size: 13px; }
.workspace-empty {
  padding: 24px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(180px, 0.8fr) minmax(220px, 1fr);
  gap: 14px;
}
.novel-focus,
.readiness-focus,
.task-focus {
  padding: 14px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}
.focus-title-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.focus-label { color: var(--ink-light); font-size: 12px; letter-spacing: 1px; }
.focus-title-row select {
  min-width: 160px;
  padding: 7px 10px;
  color: var(--paper-white);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.28);
}
.focus-summary h4 { margin: 12px 0 8px; color: var(--paper-white); font-size: 17px; }
.focus-meta { display: flex; flex-wrap: wrap; gap: 8px; color: var(--ink-light); font-size: 13px; }
.focus-meta span,
.task-metrics div {
  padding: 5px 8px;
  border-radius: 4px;
  background: rgba(212, 168, 67, 0.08);
  border: 1px solid rgba(212, 168, 67, 0.18);
}
.workspace-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.readiness-metric { display: grid; gap: 4px; margin-top: 12px; }
.readiness-metric strong { color: #ff9b9b; font-size: 34px; line-height: 1; }
.readiness-metric.passed strong { color: #8fe28f; }
.readiness-metric span { color: var(--paper-white); }
.readiness-metric small,
.metric-muted,
.task-hint { color: var(--ink-light); font-size: 13px; line-height: 1.5; }
.task-metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 12px 0 8px; }
.task-metrics div { display: grid; gap: 4px; text-align: center; }
.task-metrics strong { color: var(--gold-light); font-size: 22px; }
.task-metrics span { color: var(--ink-light); font-size: 12px; }
.next-actions {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}
.next-action {
  display: grid;
  gap: 4px;
  text-align: left;
  padding: 12px 14px;
  color: var(--paper-white);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(212, 168, 67, 0.06);
  cursor: pointer;
}
.next-action:hover { border-color: var(--gold-accent); background: rgba(212, 168, 67, 0.12); }
.next-action span { color: var(--gold-light); font-weight: 700; }
.next-action small { color: var(--ink-light); line-height: 1.4; }
.btn-small { padding: 7px 12px; font-size: 13px; }
.btn-primary { background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar)); border-color: var(--cinnabar); }
.cinnabar-text { color: var(--cinnabar); letter-spacing: 1px; }

@media (max-width: 900px) {
  .workspace-header,
  .workspace-grid,
  .next-actions { grid-template-columns: 1fr; }
  .workspace-header { align-items: flex-start; }
}
</style>
