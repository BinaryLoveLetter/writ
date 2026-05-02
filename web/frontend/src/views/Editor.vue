<template>
  <div class="editor-page">
    <div class="editor-topbar">
      <div class="topbar-left">
        <button class="btn-gothic btn-small" @click="goBack" aria-label="返回">← 返回</button>
        <h2 class="title-gothic" v-if="currentChapter">{{ currentChapter.title }}</h2>
        <h2 class="title-gothic" v-else>✍️ 创作编辑器</h2>
      </div>
      <div class="topbar-right">
        <span class="word-count">字数: {{ content.length }}</span>
        <button class="btn-gothic btn-primary" @click="saveContent" aria-label="保存">💾 保存</button>
        <button class="btn-gothic" @click="showAIPanel = !showAIPanel" aria-label="AI助手">🤖 AI助手</button>
      </div>
    </div>
    <SaveIndicator :status="saveIndicatorStatus" />

    <div class="editor-layout">
      <aside class="outline-panel gothic-card" :class="{ 'mobile-show': mobileTab === 'chapters' }">
        <h3>📋 章节列表</h3>
        <div v-if="chapterList.length === 0" class="empty-chapters">暂无章节</div>
        <div v-else class="chapter-nav">
          <div
            v-for="(ch, index) in chapterList"
            :key="ch.id"
            class="chapter-nav-item"
            :class="{ active: currentChapterId === ch.id, dragging: dragIndex === index, 'drag-over': dragOverIndex === index }"
            draggable="true"
            @click="switchChapter(ch)"
            @dragstart="onDragStart($event, index)"
            @dragover.prevent="onDragOver($event, index)"
            @dragleave="onDragLeave"
            @drop="onDrop($event, index)"
            @dragend="onDragEnd"
          >
            <span class="ch-drag">⠿</span>
            <span class="ch-num">#{{ ch.chapter_number }}</span>
            <span class="ch-title">{{ ch.title || '未命名' }}</span>
            <span class="ch-words">{{ ch.word_count || 0 }}字</span>
          </div>
        </div>
        <button class="btn-gothic btn-small" style="margin-top: 12px; width: 100%;" @click="createNewChapter" aria-label="新建章节">
          ➕ 新建章节
        </button>
      </aside>

      <main class="editor-main">
        <div class="editor-container gothic-card">
          <div class="chapter-title-input" v-if="currentChapter">
            <input
              v-model="chapterTitle"
              placeholder="章节标题"
              class="title-input"
            />
          </div>
          <textarea
            v-model="content"
            class="editor-textarea"
            placeholder="在这里开始您的创作...&#10;&#10;让文字流淌，让故事诞生... 🩸"
          ></textarea>

          <div class="editor-stats">
            <span>字数: {{ content.length }}</span>
            <span>段落: {{ paragraphs }}</span>
          </div>
        </div>
      </main>

      <aside v-if="showAIPanel" class="ai-panel gothic-card" :class="{ 'mobile-show': mobileTab === 'ai' }">
        <h3>🤖 AI助手</h3>

        <div class="ai-tabs">
          <button class="ai-tab" :class="{ active: aiTab === 'actions' }" @click="aiTab = 'actions'">操作</button>
          <button class="ai-tab" :class="{ active: aiTab === 'context' }" @click="aiTab = 'context'; loadContextPreview()">上下文</button>
          <button class="ai-tab" :class="{ active: aiTab === 'quality' }" @click="aiTab = 'quality'; loadQualityReport()">质量</button>
          <button class="ai-tab" :class="{ active: aiTab === 'foreshadow' }" @click="aiTab = 'foreshadow'; loadForeshadows()">伏笔</button>
          <button class="ai-tab" :class="{ active: aiTab === 'reader' }" @click="aiTab = 'reader'; loadReaderSim()">读者</button>
          <button class="ai-tab" :class="{ active: aiTab === 'publish' }" @click="aiTab = 'publish'">出版</button>
        </div>

        <div v-if="aiTab === 'actions'" class="ai-actions">
          <button class="btn-gothic btn-small" @click="generateChapter" aria-label="生成章节">✨ 生成章节</button>
          <button class="btn-gothic btn-small" @click="aiContinueStream" aria-label="流式续写">🔥 流式续写</button>
          <button class="btn-gothic btn-small" @click="suggestContinuation" aria-label="续写建议">💡 续写建议</button>
          <button class="btn-gothic btn-small" @click="checkConsistency" aria-label="一致性检查">🔍 一致性检查</button>
          <button class="btn-gothic btn-small" @click="summarizeText" aria-label="生成总结">📝 生成总结</button>
          <button class="btn-gothic btn-small" @click="expandSelection('detail')" aria-label="细节扩写">🎨 细节扩写</button>
          <button class="btn-gothic btn-small" @click="expandSelection('emotion')" aria-label="情感扩写">💕 情感扩写</button>
          <button class="btn-gothic btn-small" @click="expandSelection('action')" aria-label="动作扩写">⚔️ 动作扩写</button>
          <button class="btn-gothic btn-small" @click="selfCheckChapter" aria-label="章节自检">🩺 章节自检</button>
          <button class="btn-gothic btn-small" @click="antiSlopCheck" aria-label="AI痕迹检测">🧹 AI痕迹检测</button>
          <button class="btn-gothic btn-small" @click="ruleAuditCheck" aria-label="规则审查">📏 规则审查</button>
        </div>

        <div v-if="aiTab === 'context'" class="ai-context-preview">
          <div v-if="contextLoading" class="ref-loading">⏳ 加载上下文预览...</div>
          <div v-else-if="contextPreview" class="context-content">
            <div class="context-section" v-for="(section, key) in contextPreview" :key="key">
              <div class="context-header" @click="toggleContextSection(key)">
                <span>{{ contextLabels[key] || key }}</span>
                <span class="toggle-icon">{{ expandedSections[key] ? '▼' : '▶' }}</span>
              </div>
              <div v-if="expandedSections[key]" class="context-body">
                <pre>{{ section }}</pre>
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">点击"上下文"标签加载预览</div>
        </div>

        <div v-if="aiTab === 'foreshadow'" class="ai-foreshadow">
          <div v-if="foreshadowLoading" class="ref-loading">⏳ 加载伏笔数据...</div>
          <div v-else-if="foreshadows.length > 0" class="foreshadow-content">
            <div class="foreshadow-stats">
              <span class="fs-stat">🌱 已种: {{ foreshadows.filter(f => f.status === 'planted' || f.status === 'active').length }}</span>
              <span class="fs-stat">✅ 已收: {{ foreshadows.filter(f => f.status === 'resolved').length }}</span>
              <span class="fs-stat">⚠️ 紧急: {{ foreshadows.filter(f => f.urgency === 'high').length }}</span>
            </div>
            <div v-for="fs in foreshadows" :key="fs.key || fs.id" class="foreshadow-card" :class="'status-' + fs.status">
              <div class="fs-header">
                <span class="fs-name">{{ fs.description?.slice(0, 30) || fs.key || '未命名' }}</span>
                <span class="fs-status-badge" :class="'badge-' + fs.status">{{ fs.status }}</span>
              </div>
              <div class="fs-meta">
                <span v-if="fs.planted_chapter">🌱 第{{ fs.planted_chapter }}章</span>
                <span v-if="fs.target_chapter">🎯 第{{ fs.target_chapter }}章</span>
                <span v-if="fs.urgency" class="fs-urgency" :class="'urgency-' + fs.urgency">{{ fs.urgency }}</span>
              </div>
              <div v-if="fs.description" class="fs-desc">{{ fs.description }}</div>
            </div>
          </div>
          <div v-else class="ref-empty">暂无伏笔数据</div>
        </div>

        <div v-if="aiTab === 'quality'" class="ai-quality-report">
          <div v-if="qualityLoading" class="ref-loading">⏳ 加载质量报告...</div>
          <div v-else-if="qualityReport" class="quality-content">
            <div class="quality-scores">
              <div class="score-item">
                <span class="score-label">AI感</span>
                <div class="score-bar"><div class="score-fill" :style="{ width: qualityReport.ai_score + '%' }"></div></div>
                <span class="score-value">{{ qualityReport.ai_score }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">连贯性</span>
                <div class="score-bar"><div class="score-fill" :style="{ width: qualityReport.coherence_score + '%' }"></div></div>
                <span class="score-value">{{ qualityReport.coherence_score }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">一致性</span>
                <div class="score-bar"><div class="score-fill" :style="{ width: qualityReport.consistency_score + '%' }"></div></div>
                <span class="score-value">{{ qualityReport.consistency_score }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">综合</span>
                <div class="score-bar"><div class="score-fill overall" :style="{ width: qualityReport.overall_score + '%' }"></div></div>
                <span class="score-value">{{ qualityReport.overall_score }}</span>
              </div>
            </div>
            <div v-if="qualityReport.readability" class="readability-section">
              <h4>📊 追读力</h4>
              <div class="readability-score">{{ qualityReport.readability.readability_score || 0 }}/100</div>
              <div class="readability-details">
                <span>钩子: {{ (qualityReport.readability.hook_density * 100).toFixed(0) }}%</span>
                <span>爽点: {{ (qualityReport.readability.cool_point_density * 100).toFixed(0) }}%</span>
                <span>微兑现: {{ qualityReport.readability.micro_payoff_count }}</span>
                <span>债务: {{ qualityReport.readability.debt_count }}</span>
              </div>
            </div>
            <div v-if="qualityReport.issues && qualityReport.issues.length" class="issues-section">
              <h4>⚠️ 问题</h4>
              <div v-for="(issue, idx) in qualityReport.issues" :key="idx" class="issue-item">{{ issue }}</div>
            </div>
            <div v-if="qualityReport.detailed_issues && qualityReport.detailed_issues.length" class="detailed-issues-section">
              <h4>🔍 详细问题</h4>
              <div v-for="(di, idx) in qualityReport.detailed_issues" :key="idx" class="detailed-issue-item" :class="'severity-' + di.severity">
                <span class="issue-badge">{{ di.severity }}</span>
                <span class="issue-desc">{{ di.description }}</span>
                <div v-if="di.evidence" class="issue-evidence">证据：{{ di.evidence }}</div>
                <div v-if="di.suggestion" class="issue-suggestion">建议：{{ di.suggestion }}</div>
              </div>
            </div>
            <div v-if="antiSlopResult" class="anti-slop-section">
              <h4>🧹 AI痕迹检测</h4>
              <div class="slop-score-bar">
                <span>扣分: {{ antiSlopResult.slop_score }}</span>
                <span :class="antiSlopResult.slop_score > 10 ? 'score-bad' : antiSlopResult.slop_score > 0 ? 'score-ok' : 'score-good'">
                  {{ antiSlopResult.slop_score > 10 ? '较重' : antiSlopResult.slop_score > 0 ? '轻微' : '无' }}
                </span>
              </div>
              <div v-for="(issue, idx) in antiSlopResult.issues" :key="idx" class="detailed-issue-item" :class="'severity-' + issue.severity">
                <span class="issue-badge">{{ issue.severity }}</span>
                <span class="issue-desc">{{ issue.description }}</span>
                <div v-if="issue.evidence" class="issue-evidence">{{ issue.evidence }}</div>
                <div v-if="issue.suggestion" class="issue-suggestion">建议：{{ issue.suggestion }}</div>
              </div>
            </div>
            <div v-if="ruleAuditResult" class="rule-audit-section">
              <h4>📏 规则审查</h4>
              <div v-for="(issue, idx) in ruleAuditResult.issues" :key="idx" class="detailed-issue-item" :class="'severity-' + issue.severity">
                <span class="issue-badge">{{ issue.severity }}</span>
                <span class="issue-desc">{{ issue.description }}</span>
                <div v-if="issue.evidence" class="issue-evidence">{{ issue.evidence }}</div>
              </div>
            </div>
            <div class="cost-info">
              <div class="cost-header" @click="loadCostReport">
                <span>💰 成本报告</span>
                <span class="toggle-icon">{{ costReport ? '▼' : '▶' }}</span>
              </div>
              <div v-if="costReport" class="cost-body">
                <div class="cost-item">写作模型: {{ costReport.writing_calls }}次</div>
                <div class="cost-item">监控模型: {{ costReport.monitoring_calls }}次</div>
                <div class="cost-item">总调用: {{ costReport.total_calls }}次</div>
                <div class="cost-item" v-if="costReport.is_dual_model">双模型: ✅</div>
                <div class="cost-item" v-else>双模型: ❌ (未配置监控模型)</div>
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">运行一致性检查后查看质量报告</div>
        </div>

        <div v-if="aiTab === 'reader'" class="ai-reader-sim">
          <div v-if="readerLoading" class="ref-loading">⏳ 模拟读者阅读中...</div>
          <div v-else-if="readerResult" class="reader-content">
            <div class="reader-overview">
              <div class="reader-avg-score">平均分: {{ readerResult.average_score }}/10</div>
              <div class="reader-continue-rate">续读率: {{ (readerResult.continue_rate * 100).toFixed(0) }}%</div>
            </div>
            <div v-if="readerResult.top_concerns && readerResult.top_concerns.length" class="reader-concerns">
              <h4>⚠️ 共性问题</h4>
              <div v-for="(c, idx) in readerResult.top_concerns" :key="idx" class="concern-item">{{ c }}</div>
            </div>
            <div v-for="(profile, key) in readerResult.profiles" :key="key" class="reader-profile-card">
              <div class="profile-header">
                <span class="profile-name">{{ profile.profile_name }}</span>
                <span class="profile-score" :class="profile.score >= 7 ? 'score-good' : profile.score >= 5 ? 'score-ok' : 'score-bad'">{{ profile.score }}/10</span>
              </div>
              <div class="profile-continue">续读: {{ profile.will_continue }}</div>
              <div v-if="profile.favorite_part" class="profile-fav">👍 {{ profile.favorite_part.slice(0, 60) }}</div>
              <div v-if="profile.least_favorite" class="profile-least">👎 {{ profile.least_favorite.slice(0, 60) }}</div>
              <div v-if="profile.concerns && profile.concerns.length" class="profile-concerns">
                <span v-for="(c, i) in profile.concerns.slice(0, 3)" :key="i" class="concern-tag">{{ c }}</span>
              </div>
              <div v-if="profile.one_liner" class="profile-one-liner">💬 "{{ profile.one_liner }}"</div>
            </div>
          </div>
          <div v-else class="ref-empty">
            <button class="btn-gothic btn-small" @click="loadReaderSim" aria-label="模拟读者">🎭 开始模拟</button>
          </div>
        </div>

        <div v-if="aiTab === 'publish'" class="ai-publish">
          <h4>📦 出版导出</h4>
          <div class="publish-actions">
            <button class="btn-gothic btn-small" @click="exportEpub" aria-label="导出ePub">📖 导出ePub</button>
            <button class="btn-gothic btn-small" @click="exportPdf" aria-label="导出PDF">📄 导出PDF</button>
            <button class="btn-gothic btn-small" @click="generateCoverPrompt" aria-label="封面Prompt">🎨 封面Prompt</button>
            <button class="btn-gothic btn-small" @click="generateAudiobookScript" aria-label="有声书脚本">🎙️ 有声书脚本</button>
          </div>
          <div v-if="publishResult" class="publish-result">
            <div v-if="publishResult.file_path" class="publish-path">📁 {{ publishResult.file_path }}</div>
            <div v-if="publishResult.cover_prompt" class="cover-prompt">
              <h5>封面Prompt</h5>
              <pre>{{ typeof publishResult.cover_prompt === 'string' ? publishResult.cover_prompt : JSON.stringify(publishResult.cover_prompt, null, 2) }}</pre>
            </div>
          </div>
          <div v-if="publishLoading" class="ref-loading">⏳ 处理中...</div>
        </div>

        <div class="ai-outline-input" v-if="showOutlineInput">
          <label>大纲指引（可选）</label>
          <textarea
            v-model="outlineText"
            class="outline-textarea"
            placeholder="输入本章大纲，AI将按大纲方向生成..."
            rows="3"
          ></textarea>
        </div>

        <div class="reference-selector">
          <div class="ref-selector-header" @click="showRefSelector = !showRefSelector">
            <span>📚 参考风格</span>
            <span class="toggle-icon">{{ showRefSelector ? '▼' : '▶' }}</span>
          </div>
          <div v-if="showRefSelector" class="ref-selector-body">
            <div v-if="refLoading" class="ref-loading">⏳ 加载中...</div>
            <div v-else-if="availableRefs.length === 0" class="ref-empty">暂无已分析的参考小说</div>
            <div v-else class="ref-list">
              <div
                v-for="ref in availableRefs"
                :key="ref.id"
                class="ref-item"
                :class="{ selected: selectedRefIds.includes(ref.id) }"
                @click="toggleRef(ref.id)"
              >
                <span class="ref-check">{{ selectedRefIds.includes(ref.id) ? '✅' : '⬜' }}</span>
                <span class="ref-title">{{ ref.title }}</span>
                <span class="ref-genre">{{ ref.plot_types }}</span>
              </div>
            </div>
            <div v-if="selectedRefIds.length > 0" class="ref-selected-info">
              已选 {{ selectedRefIds.length }}/3 本参考
            </div>
          </div>
        </div>

        <div v-if="aiResult" class="ai-result">
          <h4>AI输出：</h4>
          <div class="result-content">{{ aiResult }}</div>
          <div class="ai-result-actions">
            <button class="btn-gothic btn-small" @click="applyAIResult" aria-label="追加到编辑器">
              ✅ 追加到编辑器
            </button>
            <button class="btn-gothic btn-small" @click="replaceWithAIResult" aria-label="替换编辑器内容">
              🔄 替换编辑器内容
            </button>
          </div>
        </div>

        <div v-if="aiLoading" class="ai-loading">
          <div class="loading-gothic"></div>
          <p>{{ aiLoadingText }}</p>
          <div v-if="streamProgress > 0" class="stream-progress">
            <div class="progress-bar">
              <div class="progress-fill" :style="{ width: Math.min(streamProgress / 30, 100) + '%' }"></div>
            </div>
            <span class="progress-text">已生成 {{ streamProgress }} 字</span>
          </div>
        </div>
      </aside>
    </div>

    <div class="mobile-tab-bar">
      <button class="mobile-tab" :class="{ active: mobileTab === 'editor' }" @click="mobileTab = 'editor'" aria-label="编辑">✍️ 编辑</button>
      <button class="mobile-tab" :class="{ active: mobileTab === 'chapters' }" @click="mobileTab = 'chapters'" aria-label="章节">📋 章节</button>
      <button class="mobile-tab" :class="{ active: mobileTab === 'ai' }" @click="mobileTab = 'ai'; showAIPanel = true" aria-label="AI助手">🤖 AI</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from '../utils/axios'
import { useChapterStore } from '../stores/chapter'
import { useNovelStore } from '../stores/novel'
import { usePresetStore } from '../stores/preset'
import { showToast } from '../utils/toast'
import { useConfirm } from '../composables/useConfirm'
import SaveIndicator from '../components/SaveIndicator.vue'

const API_BASE = axios.defaults.baseURL || '/api'

const route = useRoute()
const router = useRouter()
const chapterStore = useChapterStore()
const novelStore = useNovelStore()
const presetStore = usePresetStore()
const { confirm } = useConfirm()

const content = ref('')
const chapterTitle = ref('')
const showAIPanel = ref(false)
const aiTab = ref('actions')
const aiResult = ref('')
const aiLoading = ref(false)
const aiLoadingText = ref('AI思考中...')
const streamProgress = ref(0)
const showOutlineInput = ref(true)
const outlineText = ref('')
const showRefSelector = ref(false)
const availableRefs = ref([])
const contextPreview = ref(null)
const contextLoading = ref(false)
const expandedSections = ref({})
const qualityReport = ref(null)
const qualityLoading = ref(false)
const readerResult = ref(null)
const readerLoading = ref(false)
const publishResult = ref(null)
const publishLoading = ref(false)
const antiSlopResult = ref(null)
const ruleAuditResult = ref(null)
const costReport = ref(null)
const foreshadows = ref([])
const foreshadowLoading = ref(false)
const contextLabels = {
  foreshadowing_reminder: '🎯 伏笔提醒',
  characters_info: '👤 角色信息',
  compact_memory: '🧠 紧凑记忆',
  resource_constraints: '📦 资源约束',
  emotional_direction: '💫 情感方向',
  main_promise_check: '📜 主线承诺',
  world_setting_enhanced: '🌍 世界设定',
  lorebook_injection: '📖 知识注入',
  previous_summary: '📖 前文摘要'
}
const selectedRefIds = ref([])
const refLoading = ref(false)
const saveStatus = ref('saved')
const mobileTab = ref('editor')
const dragIndex = ref(-1)
const dragOverIndex = ref(-1)

let autoSaveTimer = null

const saveStatusText = computed(() => {
  const map = { saved: '✅ 已保存', saving: '💾 保存中...', unsaved: '● 未保存' }
  return map[saveStatus.value] || ''
})

const saveIndicatorStatus = computed(() => {
  if (saveStatus.value === 'unsaved') return 'saving'
  return saveStatus.value
})

const novelId = ref('')
const currentChapterId = ref('')
const currentChapter = ref(null)
const chapterList = ref([])

const paragraphs = computed(() => {
  return content.value.split('\n').filter(p => p.trim()).length
})

async function loadEditorData() {
  novelId.value = route.query.novel_id || ''
  currentChapterId.value = route.query.chapter_id || ''

  if (!novelId.value) return

  try {
    if (!novelStore.currentNovel || novelStore.currentNovel.id !== novelId.value) {
      await novelStore.fetchNovelById(novelId.value)
    }

    const chapters = await chapterStore.fetchChapters(novelId.value)
    chapterList.value = chapters

    if (currentChapterId.value) {
      await loadChapterContent(currentChapterId.value)
    } else if (chapters.length > 0) {
      await loadChapterContent(chapters[0].id)
    }
  } catch (error) {
    console.error('加载章节数据失败:', error)
    showToast('加载章节数据失败', 'error')
  }

  loadAvailableRefs()
}

async function loadAvailableRefs() {
  refLoading.value = true
  try {
    const genre = novelStore.currentNovel?.genre || ''
    const res = await axios.post('/references/smart-search', {
      query: genre,
      limit: 20,
    })
    const refs = res.data.data || []
    availableRefs.value = refs.filter(r => {
      if (!r.style_notes) return false
      try {
        const parsed = JSON.parse(r.style_notes)
        return !!(parsed.language_style || parsed.rhythm || parsed.plot_patterns)
      } catch { return false }
    })
  } catch {
    availableRefs.value = []
  } finally {
    refLoading.value = false
  }
}

function toggleRef(refId) {
  const idx = selectedRefIds.value.indexOf(refId)
  if (idx >= 0) {
    selectedRefIds.value.splice(idx, 1)
  } else if (selectedRefIds.value.length < 3) {
    selectedRefIds.value.push(refId)
  } else {
    showToast('最多选择3本参考小说', 'warning')
  }
}

async function loadChapterContent(chapterId) {
  try {
    const ch = await chapterStore.fetchChapterDetail(chapterId)
    currentChapter.value = ch
    currentChapterId.value = ch.id
    chapterTitle.value = ch.title || ''
    content.value = ch.content || ''
    saveStatus.value = 'saved'
  } catch (error) {
    console.error('加载章节内容失败:', error)
    showToast('加载章节内容失败', 'error')
  }
}

async function switchChapter(ch) {
  if (saveStatus.value === 'unsaved') {
    const ok = await confirm('当前章节有未保存的更改，确定要切换吗？', { title: '切换章节', type: 'warning' })
    if (!ok) {
      return
    }
  }
  router.replace({
    path: '/editor',
    query: { novel_id: novelId.value, chapter_id: ch.id }
  })
  loadChapterContent(ch.id)
  loadOutlineForChapter(ch.chapter_number)
}

async function loadOutlineForChapter(chapterNumber) {
  if (!novelId.value || !chapterNumber) {
    outlineText.value = ''
    return
  }
  try {
    const res = await axios.get(`/api/chapters/outlines/${novelId.value}`)
    if (res.data?.success && res.data.data) {
      const found = res.data.data.find(o => o.chapter_number === chapterNumber)
      outlineText.value = found?.outline || ''
    }
  } catch (error) {
    // 静默失败，不影响编辑
  }
}

async function saveContent() {
  if (!currentChapterId.value) {
    showToast('没有正在编辑的章节', 'warning')
    return
  }

  saveStatus.value = 'saving'
  try {
    await chapterStore.updateChapter(currentChapterId.value, {
      title: chapterTitle.value,
      content: content.value,
      word_count: content.value.length
    })
    saveStatus.value = 'saved'

    const idx = chapterList.value.findIndex(c => c.id === currentChapterId.value)
    if (idx !== -1) {
      chapterList.value[idx].title = chapterTitle.value
      chapterList.value[idx].word_count = content.value.length
    }
  } catch (error) {
    console.error('保存失败:', error)
    saveStatus.value = 'unsaved'
    showToast('保存失败', 'error')
  }
}

async function createNewChapter() {
  if (!novelId.value) {
    showToast('未指定小说', 'warning')
    return
  }

  const nextNum = chapterList.value.length + 1
  const title = `第${nextNum}章`

  try {
    const newCh = await chapterStore.createChapter({
      novel_id: novelId.value,
      chapter_number: nextNum,
      title: title,
      content: '',
      word_count: 0
    })
    chapterList.value.push(newCh.data || newCh)
    switchChapter(newCh.data || newCh)
    showToast('新章节已创建', 'success')
  } catch (error) {
    console.error('创建章节失败:', error)
    showToast('创建章节失败', 'error')
  }
}

function goBack() {
  if (novelId.value) {
    router.push(`/novels/${novelId.value}`)
  } else {
    router.push('/novels')
  }
}

async function generateChapter() {
  if (!novelId.value) {
    showToast('未指定小说', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const genre = novelStore.currentNovel?.genre || ''
    let worldSetting = ''
    try {
      const wsData = await presetStore.fetchWorldSettings(genre)
      worldSetting = wsData.template || ''
    } catch (e) {}

    const res = await axios.post('/ai/generate-chapter', {
      novel_id: novelId.value,
      chapter_title: chapterTitle.value || `第${chapterList.value.length + 1}章`,
      chapter_number: currentChapter.value ? currentChapter.value.chapter_number : chapterList.value.length + 1,
      outline: outlineText.value || '',
      previous_chapter: content.value ? content.value.slice(-2000) : '',
      genre: genre,
      world_setting: worldSetting,
      characters_info: '',
      reference_ids: selectedRefIds.value.length > 0 ? selectedRefIds.value : undefined
    })
    aiResult.value = res.data.content || res.data.data?.content || ''
    showToast('章节生成成功！', 'success')
  } catch (error) {
    console.error('生成失败:', error)
    showToast('生成失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function suggestContinuation() {
  if (!content.value) {
    showToast('请先输入一些内容', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const res = await axios.post('/ai/suggest-continuation', {
      text: content.value,
      style: 'continue'
    })
    aiResult.value = res.data.suggestion || ''
    showToast('续写建议已生成', 'success')
  } catch (error) {
    showToast('生成失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function checkConsistency() {
  if (!content.value) {
    showToast('请先输入内容', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const res = await axios.post('/ai/check-consistency', {
      chapter_content: content.value
    })
    aiResult.value = res.data.issues || ''
    if (res.data.quality) {
      qualityReport.value = res.data.quality
    }
    showToast('一致性检查完成', 'success')
  } catch (error) {
    showToast('检查失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function loadContextPreview() {
  if (!novelId.value) return
  contextLoading.value = true
  try {
    const res = await axios.get(`/novels/${novelId.value}/context-preview`)
    if (res.data && typeof res.data === 'object') {
      const filtered = {}
      for (const [key, value] of Object.entries(res.data)) {
        if (value && typeof value === 'string' && value.trim()) {
          filtered[key] = value
        }
      }
      contextPreview.value = Object.keys(filtered).length > 0 ? filtered : null
    }
  } catch {
    contextPreview.value = null
  } finally {
    contextLoading.value = false
  }
}

function loadQualityReport() {
  if (qualityReport.value) return
}

async function loadReaderSim() {
  if (!novelId.value || !currentChapter.value) {
    showToast('请先选择章节', 'warning')
    return
  }
  readerLoading.value = true
  try {
    const chNum = currentChapter.value.chapter_number
    const res = await axios.post(`/novels/${novelId.value}/reader-simulation/${chNum}`)
    readerResult.value = res.data.data || null
    showToast('读者模拟完成', 'success')
  } catch (error) {
    showToast('读者模拟失败', 'error')
  } finally {
    readerLoading.value = false
  }
}

async function exportEpub() {
  if (!novelId.value) return
  publishLoading.value = true
  try {
    const res = await axios.post(`/novels/${novelId.value}/export-epub`)
    publishResult.value = res.data.data || {}
    showToast('ePub导出成功', 'success')
  } catch (error) {
    showToast('ePub导出失败', 'error')
  } finally {
    publishLoading.value = false
  }
}

async function exportPdf() {
  if (!novelId.value) return
  publishLoading.value = true
  try {
    const res = await axios.post(`/novels/${novelId.value}/export-pdf`)
    publishResult.value = res.data.data || {}
    showToast('PDF导出成功', 'success')
  } catch (error) {
    showToast('PDF导出失败', 'error')
  } finally {
    publishLoading.value = false
  }
}

async function generateCoverPrompt() {
  if (!novelId.value) return
  publishLoading.value = true
  try {
    const res = await axios.post(`/novels/${novelId.value}/generate-cover-prompt`)
    publishResult.value = res.data.data || {}
    showToast('封面Prompt生成成功', 'success')
  } catch (error) {
    showToast('封面Prompt生成失败', 'error')
  } finally {
    publishLoading.value = false
  }
}

async function generateAudiobookScript() {
  if (!novelId.value) return
  publishLoading.value = true
  try {
    const res = await axios.post(`/novels/${novelId.value}/generate-audiobook-script`)
    publishResult.value = res.data.data || {}
    showToast('有声书脚本生成成功', 'success')
  } catch (error) {
    showToast('有声书脚本生成失败', 'error')
  } finally {
    publishLoading.value = false
  }
}

async function antiSlopCheck() {
  if (!novelId.value || !currentChapter.value) {
    showToast('请先选择章节', 'warning')
    return
  }
  aiLoading.value = true
  try {
    const chNum = currentChapter.value.chapter_number
    const res = await axios.post(`/novels/${novelId.value}/anti-slop/${chNum}`)
    antiSlopResult.value = res.data.data || null
    aiTab.value = 'quality'
    showToast(`AI痕迹检测完成，扣分${antiSlopResult.value?.slop_score || 0}`, 'success')
  } catch (error) {
    showToast('AI痕迹检测失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function ruleAuditCheck() {
  if (!novelId.value || !currentChapter.value) {
    showToast('请先选择章节', 'warning')
    return
  }
  aiLoading.value = true
  try {
    const chNum = currentChapter.value.chapter_number
    const res = await axios.post(`/novels/${novelId.value}/rule-audit/${chNum}`)
    ruleAuditResult.value = res.data.data || null
    aiTab.value = 'quality'
    const critical = (ruleAuditResult.value?.issues || []).filter(i => i.severity === 'critical').length
    showToast(`规则审查完成，${critical}个严重问题`, critical > 0 ? 'warning' : 'success')
  } catch (error) {
    showToast('规则审查失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function loadCostReport() {
  if (costReport.value) {
    costReport.value = null
    return
  }
  try {
    const res = await axios.get('/novels/cost-report')
    costReport.value = res.data.data || null
  } catch {
    costReport.value = null
  }
}

async function loadForeshadows() {
  if (!novelId.value) return
  foreshadowLoading.value = true
  try {
    const res = await axios.get(`/chapters/foreshadows/${novelId.value}`)
    const data = res.data.data || res.data
    foreshadows.value = Array.isArray(data) ? data : (data.hooks || data.foreshadows || [])
  } catch {
    foreshadows.value = []
  } finally {
    foreshadowLoading.value = false
  }
}

function toggleContextSection(key) {
  expandedSections.value[key] = !expandedSections.value[key]
}

async function summarizeText() {
  if (!content.value) {
    showToast('请先输入内容', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const res = await axios.post('/ai/summarize', {
      text: content.value,
      summary_type: 'plot'
    })
    aiResult.value = res.data.summary || ''
    showToast('总结生成成功', 'success')
  } catch (error) {
    showToast('总结失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function expandSelection(expandType) {
  const textarea = document.querySelector('.editor-textarea')
  const selectedText = textarea ? textarea.value.substring(textarea.selectionStart, textarea.selectionEnd) : ''

  if (!selectedText.trim()) {
    showToast('请先在编辑器中选中要扩写的文本', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const res = await axios.post('/chapters/ai-expand', null, {
      params: {
        novel_id: novelId.value,
        selected_text: selectedText,
        expand_type: expandType
      }
    })
    const data = res.data.data || res.data
    aiResult.value = data.expanded_text || ''
    showToast(`扩写成功（${data.original_length}→${data.expanded_length}字）`, 'success')
  } catch (error) {
    showToast('扩写失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
  } finally {
    aiLoading.value = false
  }
}

async function selfCheckChapter() {
  if (!content.value.trim()) {
    showToast('请先输入章节内容', 'warning')
    return
  }

  aiLoading.value = true
  try {
    const res = await axios.post('/ai/self-check', {
      content: content.value,
      chapter_num: currentChapter.value?.chapter_number || 1,
      genre: novelStore.currentNovel?.genre || ''
    })
    const data = res.data
    const checkResult = data.check_result || data.data?.check_result || ''
    const overall = data.verdict || data.data?.verdict || ''
    const rating = data.overall_rating || data.data?.overall_rating || ''

    let resultText = `🩺 章节自检结果\n`
    if (overall) resultText += `综合判定：${overall === 'PASS' ? '✅ 通过' : overall === 'PARTIAL' ? '⚠️ 部分通过' : '❌ 未通过'}\n`
    if (rating) resultText += `评分：${rating}\n\n`
    resultText += checkResult

    aiResult.value = resultText
    showToast('自检完成', 'success')
  } catch (error) {
    showToast('自检失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
  } finally {
    aiLoading.value = false
  }
}

function applyAIResult() {
  content.value += '\n\n' + aiResult.value
  aiResult.value = ''
  showToast('已追加到编辑器', 'success')
}

function replaceWithAIResult() {
  content.value = aiResult.value
  aiResult.value = ''
  showToast('已替换编辑器内容', 'success')
}

async function aiContinueStream() {
  if (!novelId.value) {
    showToast('未指定小说', 'warning')
    return
  }
  if (!content.value) {
    showToast('请先输入一些内容作为续写起点', 'warning')
    return
  }

  aiLoading.value = true
  aiLoadingText.value = 'AI正在续写...'
  aiResult.value = ''
  streamProgress.value = 0

  try {
    const response = await fetch(`${API_BASE}/chapters/ai-continue`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        novel_id: novelId.value,
        current_content: content.value,
        continue_length: 3000,
        style_hint: '',
        outline: outlineText.value,
        stream: true
      })
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const data = JSON.parse(line.slice(6))

        if (data.error) {
          throw new Error(data.error)
        }
        if (data.done) {
          aiLoadingText.value = `续写完成！共 ${data.length} 字`
          break
        }
        if (data.content) {
          aiResult.value += data.content
          streamProgress.value = data.length
        }
      }
    }

    showToast(`流式续写完成，共 ${streamProgress.value} 字`, 'success')
  } catch (error) {
    console.error('流式续写失败:', error)
    showToast('流式续写失败: ' + error.message, 'error')
  } finally {
    aiLoading.value = false
    streamProgress.value = 0
  }
}

watch(() => route.query, (newVal, oldVal) => {
  if (newVal.novel_id && newVal.novel_id !== oldVal.novel_id) {
    loadEditorData()
  } else if (newVal.chapter_id && newVal.chapter_id !== oldVal.chapter_id) {
    loadEditorData()
  }
})

watch([content, chapterTitle], () => {
  if (!currentChapterId.value) return
  saveStatus.value = 'unsaved'
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
  autoSaveTimer = setTimeout(() => {
    saveContent()
  }, 3000)
})

onMounted(() => {
  loadEditorData()
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
})

function handleKeydown(e) {
  if (e.ctrlKey || e.metaKey) {
    if (e.key === 's') {
      e.preventDefault()
      saveContent()
    } else if (e.key === 'Enter') {
      e.preventDefault()
      suggestContinuation()
    }
  }
}

function onDragStart(e, index) {
  dragIndex.value = index
  e.dataTransfer.effectAllowed = 'move'
}

function onDragOver(e, index) {
  e.dataTransfer.dropEffect = 'move'
  dragOverIndex.value = index
}

function onDragLeave() {
  dragOverIndex.value = -1
}

function onDrop(e, index) {
  e.preventDefault()
  const from = dragIndex.value
  const to = index
  if (from === to || from < 0) {
    dragIndex.value = -1
    dragOverIndex.value = -1
    return
  }

  const item = chapterList.value.splice(from, 1)[0]
  chapterList.value.splice(to, 0, item)

  chapterList.value.forEach((ch, i) => {
    ch.chapter_number = i + 1
  })

  dragIndex.value = -1
  dragOverIndex.value = -1
  saveChapterOrder()
}

function onDragEnd() {
  dragIndex.value = -1
  dragOverIndex.value = -1
}

async function saveChapterOrder() {
  try {
    const orders = chapterList.value.map((ch, i) => ({
      id: ch.id,
      chapter_number: i + 1
    }))
    await axios.put('/chapters/reorder', { orders }, { silent: true })
  } catch {
    showToast('章节排序保存失败', 'warning')
  }
}
</script>

<style scoped>
.editor-page {
  animation: fadeIn 0.6s ease-in;
}



.editor-topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 8px;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.topbar-left h2 {
  margin: 0;
  font-size: 18px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.word-count {
  color: var(--ink-light);
  font-size: 13px;
}

.save-status {
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 4px;
  transition: all 0.3s;
}

.save-status.saved {
  color: var(--jade-light);
  opacity: 0.7;
}

.save-status.saving {
  color: var(--gold-accent);
  animation: pulse 1s ease-in-out infinite;
}

.save-status.unsaved {
  color: var(--cinnabar-light);
}

@keyframes pulse {
  0%, 100% { opacity: 0.6; }
  50% { opacity: 1; }
}

.editor-layout {
  display: grid;
  grid-template-columns: 220px 1fr 320px;
  gap: 16px;
  min-height: 700px;
}

.outline-panel {
  height: fit-content;
  max-height: 80vh;
  overflow-y: auto;
  padding: 16px;
}

.outline-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 12px;
  font-size: 15px;
  letter-spacing: 1px;
}

.empty-chapters {
  text-align: center;
  padding: 20px;
  color: var(--ink-medium);
  font-size: 13px;
}

.chapter-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chapter-nav-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--bg-tertiary);
  border-left: 3px solid var(--border-gold);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}

.chapter-nav-item:hover {
  background: var(--bg-secondary);
  border-left-color: var(--gold-accent);
  transform: translateX(3px);
}

.chapter-nav-item.active {
  border-left-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.1);
}

.chapter-nav-item.dragging {
  opacity: 0.4;
  transform: scale(0.95);
}

.chapter-nav-item.drag-over {
  border-top: 2px solid var(--gold-accent);
}

.ch-drag {
  color: var(--ink-medium);
  font-size: 12px;
  cursor: grab;
  flex-shrink: 0;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.chapter-nav-item:hover .ch-drag {
  opacity: 1;
}

.ch-num {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.ch-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--paper-white);
}

.ch-words {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.editor-main {
  min-width: 0;
}

.editor-container {
  min-height: 700px;
  display: flex;
  flex-direction: column;
  padding: 16px;
}

.chapter-title-input {
  margin-bottom: 12px;
}

.title-input {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 1px;
}

.title-input:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.editor-textarea {
  flex: 1;
  width: 100%;
  min-height: 500px;
  background: var(--bg-secondary);
  border: 2px solid var(--border-gold);
  border-radius: 6px;
  padding: 20px;
  color: var(--paper-white);
  font-family: var(--font-primary);
  font-size: 16px;
  line-height: 1.8;
  resize: none;
}

.editor-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 15px rgba(212, 168, 67, 0.15);
}

.editor-stats {
  display: flex;
  gap: 20px;
  padding: 10px 0;
  color: var(--ink-light);
  font-size: 14px;
  border-top: 1px solid var(--border-ink);
  margin-top: 10px;
}

.ai-panel {
  height: fit-content;
  display: flex;
  flex-direction: column;
  gap: 15px;
  padding: 16px;
}

.ai-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 10px;
  font-size: 15px;
  letter-spacing: 1px;
}

.ai-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ai-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #333);
  padding-bottom: 8px;
}

.ai-tab {
  flex: 1;
  padding: 6px 8px;
  font-size: 12px;
  background: transparent;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-secondary, #aaa);
  cursor: pointer;
  transition: all 0.2s;
}

.ai-tab.active {
  background: var(--accent-color, #8b0000);
  color: #fff;
  border-color: var(--accent-color, #8b0000);
}

.ai-context-preview,
.ai-quality-report,
.ai-reader-sim,
.ai-publish {
  max-height: 400px;
  overflow-y: auto;
}

.reader-overview {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  text-align: center;
}

.reader-avg-score {
  font-size: 18px;
  font-weight: bold;
  color: #d4a017;
}

.reader-continue-rate {
  font-size: 14px;
  color: var(--text-secondary, #aaa);
}

.reader-concerns h4 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.concern-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid #ffc107;
  margin-bottom: 3px;
}

.reader-profile-card {
  padding: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
}

.profile-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.profile-name {
  font-weight: bold;
  font-size: 14px;
}

.profile-score {
  font-weight: bold;
  font-size: 16px;
}

.profile-score.score-good { color: #28a745; }
.profile-score.score-ok { color: #ffc107; }
.profile-score.score-bad { color: #dc3545; }

.profile-continue {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.profile-fav, .profile-least {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 3px;
}

.profile-concerns {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 4px 0;
}

.concern-tag {
  font-size: 10px;
  padding: 2px 6px;
  background: rgba(255, 193, 7, 0.15);
  border-radius: 3px;
  color: #ffc107;
}

.profile-one-liner {
  font-size: 11px;
  font-style: italic;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
}

.publish-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.publish-result {
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-top: 8px;
}

.publish-path {
  font-size: 12px;
  color: #28a745;
  word-break: break-all;
}

.cover-prompt h5 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.cover-prompt pre {
  font-size: 11px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
}

.anti-slop-section,
.rule-audit-section {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.anti-slop-section h4,
.rule-audit-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
}

.slop-score-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 13px;
}

.score-good { color: #28a745; }
.score-ok { color: #ffc107; }
.score-bad { color: #dc3545; }

.cost-info {
  margin-top: 12px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  overflow: hidden;
}

.cost-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.cost-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.cost-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.cost-item {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  padding: 2px 0;
}

.ai-foreshadow {
  max-height: 400px;
  overflow-y: auto;
}

.foreshadow-stats {
  display: flex;
  gap: 12px;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-bottom: 10px;
  justify-content: space-around;
}

.fs-stat {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
}

.foreshadow-card {
  padding: 8px 10px;
  margin-bottom: 6px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  border-left: 3px solid var(--border-color, #333);
}

.foreshadow-card.status-planted,
.foreshadow-card.status-active {
  border-left-color: #28a745;
}

.foreshadow-card.status-resolved {
  border-left-color: #6c757d;
  opacity: 0.7;
}

.foreshadow-card.status-overdue {
  border-left-color: #dc3545;
}

.fs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.fs-name {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  font-weight: 500;
}

.fs-status-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  font-weight: bold;
  text-transform: uppercase;
}

.badge-planted, .badge-active { background: rgba(40, 167, 69, 0.2); color: #28a745; }
.badge-resolved { background: rgba(108, 117, 125, 0.2); color: #6c757d; }
.badge-overdue { background: rgba(220, 53, 69, 0.2); color: #dc3545; }

.fs-meta {
  display: flex;
  gap: 10px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.fs-urgency { font-weight: bold; }
.urgency-high { color: #dc3545; }
.urgency-medium { color: #ffc107; }
.urgency-low { color: #28a745; }

.fs-desc {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  line-height: 1.4;
}

.context-section {
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  margin-bottom: 6px;
}

.context-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.context-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.context-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.context-body pre {
  font-size: 12px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

.quality-scores {
  margin-bottom: 12px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.score-label {
  width: 50px;
  color: var(--text-secondary, #aaa);
}

.score-bar {
  flex: 1;
  height: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: var(--accent-color, #8b0000);
  border-radius: 4px;
  transition: width 0.3s;
}

.score-fill.overall {
  background: linear-gradient(90deg, var(--accent-color, #8b0000), #d4a017);
}

.score-value {
  width: 30px;
  text-align: right;
  color: var(--text-primary, #ddd);
}

.readability-section {
  margin: 12px 0;
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
}

.readability-section h4 {
  margin: 0 0 8px 0;
  font-size: 13px;
}

.readability-score {
  font-size: 28px;
  font-weight: bold;
  color: #d4a017;
  text-align: center;
  margin-bottom: 8px;
}

.readability-details {
  display: flex;
  justify-content: space-around;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.issues-section,
.detailed-issues-section {
  margin-top: 12px;
}

.issues-section h4,
.detailed-issues-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
}

.issue-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid var(--border-color, #333);
  margin-bottom: 4px;
}

.detailed-issue-item {
  padding: 8px;
  margin-bottom: 6px;
  border-radius: 4px;
  border-left: 3px solid var(--border-color, #333);
  font-size: 12px;
}

.detailed-issue-item.severity-critical {
  border-left-color: #dc3545;
  background: rgba(220, 53, 69, 0.1);
}

.detailed-issue-item.severity-warning {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.1);
}

.detailed-issue-item.severity-info {
  border-left-color: #17a2b8;
  background: rgba(23, 162, 184, 0.1);
}

.issue-badge {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: bold;
  margin-right: 6px;
  text-transform: uppercase;
}

.severity-critical .issue-badge {
  background: #dc3545;
  color: #fff;
}

.severity-warning .issue-badge {
  background: #ffc107;
  color: #000;
}

.severity-info .issue-badge {
  background: #17a2b8;
  color: #fff;
}

.issue-desc {
  color: var(--text-primary, #ddd);
}

.issue-evidence,
.issue-suggestion {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
  padding-left: 12px;
}

.btn-small {
  padding: 8px;
  font-size: 13px;
}

.ai-result {
  margin-top: 15px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.ai-result h4 {
  color: var(--gold-accent);
  margin-bottom: 8px;
  font-size: 13px;
}

.result-content {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
}

.ai-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 20px;
}

.ai-loading p {
  color: var(--ink-light);
  font-size: 14px;
}

.stream-progress {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.progress-bar {
  width: 100%;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar), var(--gold-accent));
  border-radius: 2px;
  transition: width 0.3s ease;
}

.progress-text {
  color: var(--gold-accent);
  font-size: 12px;
}

.ai-outline-input {
  margin-top: 10px;
}

.reference-selector {
  margin-top: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  overflow: hidden;
}

.ref-selector-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  background: rgba(212, 168, 67, 0.08);
  cursor: pointer;
  font-size: 13px;
  color: var(--gold-light);
  user-select: none;
}

.ref-selector-header:hover {
  background: rgba(212, 168, 67, 0.15);
}

.toggle-icon {
  font-size: 10px;
}

.ref-selector-body {
  padding: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.ref-loading, .ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}

.ref-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ref-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: var(--ink-light);
  transition: all 0.15s ease;
}

.ref-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.ref-item.selected {
  background: rgba(212, 168, 67, 0.12);
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.3);
}

.ref-check {
  flex-shrink: 0;
  width: 16px;
}

.ref-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ref-genre {
  flex-shrink: 0;
  font-size: 10px;
  padding: 1px 5px;
  background: rgba(194, 58, 43, 0.15);
  border-radius: 8px;
  border: 1px solid var(--border-gold);
}

.ref-selected-info {
  text-align: center;
  padding: 6px;
  font-size: 11px;
  color: var(--gold-accent);
  border-top: 1px solid var(--border-ink);
  margin-top: 6px;
}

.ai-outline-input label {
  color: var(--ink-light);
  font-size: 12px;
  display: block;
  margin-bottom: 4px;
}

.outline-textarea {
  width: 100%;
  padding: 8px 10px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  color: var(--paper-white);
  font-family: var(--font-primary);
  font-size: 13px;
  line-height: 1.5;
  resize: vertical;
}

.outline-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.ai-result-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

@media (max-width: 1200px) {
  .editor-layout {
    grid-template-columns: 1fr;
  }

  .outline-panel,
  .ai-panel {
    display: none;
  }

  .outline-panel.mobile-show,
  .ai-panel.mobile-show {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 60px;
    z-index: 200;
    max-height: none;
    border-radius: 0;
    overflow-y: auto;
  }

  .mobile-tab-bar {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: 60px;
    background: var(--bg-dark);
    border-top: 1px solid var(--border-gold);
    z-index: 300;
  }

  .mobile-tab {
    flex: 1;
    background: none;
    border: none;
    color: var(--ink-light);
    font-size: 14px;
    font-family: var(--font-primary);
    cursor: pointer;
    transition: all 0.2s;
    padding: 8px;
  }

  .mobile-tab.active {
    color: var(--gold-accent);
    background: rgba(212, 168, 67, 0.08);
  }
}

@media (min-width: 1201px) {
  .mobile-tab-bar {
    display: none;
  }
}
</style>
