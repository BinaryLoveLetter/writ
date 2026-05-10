<template>
  <section class="chapter-interventions gothic-card" data-testid="chapter-intervention-panel" aria-label="章节人工干预">
    <div class="intervention-header">
      <div>
        <h3 class="cinnabar-text">章节人工干预</h3>
        <p>离线汇总短章、发布问题、自检状态和可执行动作</p>
      </div>
      <button class="btn-gothic btn-small" data-testid="intervention-refresh" @click="loadInterventions" :disabled="loading">
        {{ loading ? '刷新中...' : '刷新' }}
      </button>
    </div>

    <div v-if="loading && chapters.length === 0" class="intervention-empty">正在加载章节干预建议...</div>
    <div v-else-if="chapters.length === 0" class="intervention-empty">暂无章节，生成或新建章节后可查看干预建议。</div>

    <template v-else>
      <div class="intervention-summary">
        <div><strong>{{ summary.total || 0 }}</strong><span>章节</span></div>
        <div><strong>{{ summary.blocker || 0 }}</strong><span>阻断</span></div>
        <div><strong>{{ summary.warning || 0 }}</strong><span>待优化</span></div>
        <div><strong>{{ summary.ready || 0 }}</strong><span>可复核</span></div>
      </div>

      <div class="intervention-list">
        <div v-for="chapter in visibleChapters" :key="chapter.chapter_id" class="intervention-row" :class="chapter.priority">
          <div class="chapter-main">
            <div class="chapter-line">
              <span class="priority-badge">{{ priorityText(chapter.priority) }}</span>
              <strong>#{{ chapter.chapter_number }} {{ chapter.title }}</strong>
            </div>
            <div class="chapter-meta">
              <span>{{ chapter.word_count || 0 }}/{{ chapter.target_words || 0 }} 字</span>
              <span>{{ chapter.has_self_check ? `自检 ${chapter.self_check_rating || '已完成'}` : '未自检' }}</span>
              <span v-if="chapter.issue_count">{{ chapter.issue_count }} 个发布问题</span>
            </div>
            <div v-if="chapter.issues?.length" class="issue-hints">
              <span v-for="issue in chapter.issues.slice(0, 2)" :key="`${chapter.chapter_number}-${issue.code}`">
                {{ issue.code }}：{{ issue.suggestion || issue.message }}
              </span>
            </div>
          </div>

          <div class="chapter-actions">
            <button class="btn-gothic btn-small btn-primary" @click="$emit('open-chapter', chapter.chapter_number)">
              编辑
            </button>
            <button class="btn-gothic btn-small" @click="$emit('run-checklist', chapter.chapter_number)">
              清单
            </button>
            <button class="btn-gothic btn-small" @click="$emit('run-quality-check', chapter.chapter_number)">
              审计
            </button>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import axios from '../utils/axios'
import { showToast } from '../utils/toast'

const props = defineProps({
  novelId: { type: String, default: '' },
})

defineEmits(['open-chapter', 'run-checklist', 'run-quality-check'])

const loading = ref(false)
const summary = ref({})
const chapters = ref([])

const visibleChapters = computed(() =>
  [...chapters.value].sort((left, right) => priorityRank(left.priority) - priorityRank(right.priority)).slice(0, 8)
)

function priorityRank(priority) {
  return { blocker: 0, warning: 1, ready: 2 }[priority] ?? 3
}

function priorityText(priority) {
  return { blocker: '阻断', warning: '待优化', ready: '可复核' }[priority] || '未知'
}

async function loadInterventions() {
  if (!props.novelId) return
  loading.value = true
  try {
    const res = await axios.get(`/chapters/interventions/${props.novelId}`)
    const data = res.data.data || res.data
    summary.value = data.summary || {}
    chapters.value = data.chapters || []
  } catch (error) {
    showToast('章节干预建议加载失败', 'warning')
  } finally {
    loading.value = false
  }
}

watch(() => props.novelId, () => {
  summary.value = {}
  chapters.value = []
  loadInterventions()
})

onMounted(() => {
  loadInterventions()
})
</script>

<style scoped>
.chapter-interventions { margin: 20px 0; padding: 22px; }
.intervention-header { display: flex; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 16px; }
.intervention-header h3 { margin: 0 0 4px 0; font-size: 18px; }
.intervention-header p { margin: 0; color: var(--ink-light); font-size: 13px; }
.intervention-empty {
  padding: 22px;
  color: var(--ink-light);
  border: 1px dashed var(--border-ink);
  border-radius: 6px;
  text-align: center;
}
.intervention-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}
.intervention-summary div {
  display: grid;
  gap: 4px;
  text-align: center;
  padding: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.16);
}
.intervention-summary strong { color: var(--gold-light); font-size: 22px; }
.intervention-summary span { color: var(--ink-light); font-size: 12px; }
.intervention-list { display: grid; gap: 10px; }
.intervention-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
  padding: 13px 14px;
  border-left: 3px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.18);
}
.intervention-row.blocker { border-left-color: #ef5350; }
.intervention-row.warning { border-left-color: #ffc107; }
.intervention-row.ready { border-left-color: #4caf50; }
.chapter-line { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 8px; }
.chapter-line strong { color: var(--paper-white); }
.priority-badge {
  padding: 2px 8px;
  border-radius: 12px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.16);
  font-size: 12px;
}
.chapter-meta { display: flex; flex-wrap: wrap; gap: 10px; color: var(--ink-light); font-size: 13px; }
.issue-hints { display: grid; gap: 4px; margin-top: 8px; color: #ffc107; font-size: 12px; line-height: 1.5; }
.chapter-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; gap: 8px; }
.btn-small { padding: 7px 12px; font-size: 13px; }
.btn-primary { background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar)); border-color: var(--cinnabar); }
.cinnabar-text { color: var(--cinnabar); letter-spacing: 1px; }

@media (max-width: 760px) {
  .intervention-header,
  .intervention-row { grid-template-columns: 1fr; align-items: flex-start; }
  .intervention-summary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .chapter-actions { justify-content: flex-start; }
}
</style>
