<template>
  <div class="novel-detail" v-if="novel">
    <!-- 面包屑导航 -->
    <div class="breadcrumb">
      <router-link to="/novels">📚 小说管理</router-link>
      <span>/</span>
      <span>{{ novel.title }}</span>
    </div>

    <!-- 小说基本信息 -->
    <div class="novel-header gothic-card">
      <div class="novel-cover">
        <div class="cover-placeholder">📜</div>
      </div>
      
      <div class="novel-info">
        <h1 class="title-gothic">{{ novel.title }}</h1>
        <div class="meta-tags">
          <!-- 显示多类型 -->
          <template v-if="novel.genreArray && novel.genreArray.length > 0">
            <span v-for="(genre, idx) in novel.genreArray" :key="idx" class="tag genre">{{ genre }}</span>
          </template>
          <span v-else class="tag genre">{{ novel.genre || '未分类' }}</span>
          <span class="tag author">作者: {{ novel.author || '未设置' }}</span>
          <span class="tag date">创建: {{ formatDate(novel.created_at) }}</span>
        </div>
        
        <p class="description">{{ novel.description || '暂无描述' }}</p>
        
        <div class="action-buttons">
          <button class="btn-gothic btn-primary" @click="enterEditor">
            ✍️ 进入编辑器
          </button>
          <button class="btn-gothic" @click="generateNextChapter">
            🤖 生成下一章
          </button>
          <button class="btn-gothic btn-accent" @click="showFullGenerator = true">
            🚀 一键生成全书
          </button>
          <button class="btn-gothic btn-small" @click="editNovel">
            ✏️ 编辑
          </button>
          <button class="btn-gothic btn-small btn-danger" @click="deleteNovel">
            🗑️ 删除
          </button>
        </div>
      </div>
    </div>

    <!-- 统计信息 -->
    <div class="stats-row">
      <div class="stat-box gothic-card">
        <div class="stat-icon">📝</div>
        <div class="stat-value">{{ chapters.length }}</div>
        <div class="stat-label">章节数</div>
      </div>
      
      <div class="stat-box gothic-card">
        <div class="stat-icon">👥</div>
        <div class="stat-value">{{ characters.length }}</div>
        <div class="stat-label">角色数</div>
      </div>
      
      <div class="stat-box gothic-card">
        <div class="stat-icon">✍️</div>
        <div class="stat-value">{{ totalWords }}</div>
        <div class="stat-label">总字数</div>
      </div>
    </div>

    <!-- 章节列表 -->
    <div class="section gothic-card">
      <div class="section-header">
        <h3>📜 章节列表</h3>
        <button class="btn-gothic btn-small" @click="createNewChapter">
          ➕ 新建章节
        </button>
      </div>
      
      <div v-if="chapters.length === 0" class="empty-hint">
        <p>暂无章节，点击"新建章节"或"生成下一章"开始创作</p>
      </div>
      
      <div v-else class="chapter-list">
        <div 
          v-for="chapter in chapters" 
          :key="chapter.id"
          class="chapter-item"
          @click="openChapter(chapter)"
        >
          <div class="chapter-number">#{{ chapter.chapter_number }}</div>
          <div class="chapter-content">
            <h4>
              {{ chapter.title }}
              <span v-if="chapter.selfCheckRating" class="self-check-badge" :class="chapter.selfCheckRating">{{ chapter.selfCheckRating }}</span>
            </h4>
            <p class="chapter-preview">{{ chapter.content?.substring(0, 100) || '暂无内容' }}...</p>
            <div class="chapter-meta">
              <span>字数: {{ chapter.word_count || 0 }}</span>
              <span>更新: {{ formatDate(chapter.updated_at) }}</span>
            </div>
          </div>
          <div class="chapter-actions">
            <button class="btn-icon" @click.stop="viewSelfCheck(chapter)" title="自检报告" v-if="chapter.selfCheckRating">
              🔍
            </button>
            <button class="btn-icon" @click.stop="runSelfCheck(chapter)" title="运行自检">
              📋
            </button>
            <button class="btn-icon" @click.stop="editChapter(chapter)" title="编辑">
              ✏️
            </button>
            <button class="btn-icon" @click.stop="deleteChapter(chapter)" title="删除">
              🗑️
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 角色列表 -->
    <div class="section gothic-card">
      <div class="section-header">
        <h3>👥 角色列表</h3>
        <router-link :to="{ path: '/characters', query: { novel_id: novelId }}" class="btn-gothic btn-small">
          ➕ 添加角色
        </router-link>
      </div>
      
      <div v-if="characters.length === 0" class="empty-hint">
        <p>暂无角色，建议先创建主要角色再进行创作</p>
      </div>
      
      <div v-else class="character-grid">
        <div 
          v-for="char in characters" 
          :key="char.id"
          class="character-card-mini"
        >
          <div class="char-avatar">{{ char.name[0] }}</div>
          <div class="char-info">
            <h4>{{ char.name }}</h4>
            <span class="char-role">{{ char.role }}</span>
            <p class="char-desc">{{ char.description }}</p>
          </div>
        </div>
      </div>
    </div>
  </div>
  
  <div v-else class="loading-state">
    <div class="spinner"></div>
    <p>加载中...</p>
  </div>

  <!-- 一键生成全书对话框 -->
  <FullNovelGenerator 
    :novel-id="novelId" 
    :visible="showFullGenerator"
    @close="showFullGenerator = false"
    @success="loadNovelDetail"
  />

  <!-- 自检详情弹窗 -->
  <div v-if="showSelfCheckModal" class="modal-overlay" @click.self="showSelfCheckModal = false">
    <div class="modal-content gothic-card self-check-modal">
      <div class="modal-header">
        <h3 class="cinnabar-text">📋 章节自检报告</h3>
        <button class="btn-close" @click="showSelfCheckModal = false">✕</button>
      </div>
      <div class="modal-body">
        <div v-if="selfCheckLoading" class="loading-state">
          <div class="spinner"></div>
          <p>正在运行AI自检...</p>
        </div>
        <div v-else-if="selfCheckData" class="self-check-result">
          <div class="rating-badge" :class="selfCheckData.overall_rating">
            {{ selfCheckData.overall_rating }}
          </div>
          <div class="check-stats" v-if="selfCheckData.fail_count !== undefined">
            <span class="stat-pass">✓ PASS: {{ selfCheckData.pass_count }}</span>
            <span class="stat-partial">◐ PARTIAL: {{ selfCheckData.partial_count }}</span>
            <span class="stat-fail">✗ FAIL: {{ selfCheckData.fail_count }}</span>
          </div>
          <div class="check-text" v-html="formatCheckResult(selfCheckData.check_result)"></div>
        </div>
        <div v-else class="empty-hint">
          <p>暂无自检结果</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from '../utils/axios'
import { showToast } from '../utils/toast'
import FullNovelGenerator from '../components/FullNovelGenerator.vue'

const route = useRoute()
const router = useRouter()

const novelId = computed(() => route.params.id)
const novel = ref(null)
const chapters = ref([])
const characters = ref([])
const showFullGenerator = ref(false)
const showSelfCheckModal = ref(false)
const selfCheckData = ref(null)
const selfCheckLoading = ref(false)

const totalWords = computed(() => {
  return chapters.value.reduce((sum, ch) => sum + (ch.word_count || 0), 0)
})

// 加载小说详情
async function loadNovelDetail() {
  if (!novelId.value) {
    console.error('小说ID不存在')
    showToast('无效的小说ID', 'error')
    return
  }
  
  try {
    console.log('正在加载小说详情, ID:', novelId.value)
    const response = await axios.get(`/novels/${novelId.value}`)
    
    // 处理API响应格式
    novel.value = response.data.data || response.data
    console.log('小说数据加载成功:', novel.value)
    
    // 将genre字符串转换为数组（用于显示）
    if (novel.value && novel.value.genre && typeof novel.value.genre === 'string') {
      novel.value.genreArray = novel.value.genre.split(',').map(g => g.trim()).filter(g => g)
    }
    
    // 加载章节列表
    const chaptersResponse = await axios.get('/chapters/', {
      params: { novel_id: novelId.value }
    })
    chapters.value = chaptersResponse.data.data || chaptersResponse.data || []
    console.log('章节数据加载成功:', chapters.value.length, '章')
    
    try {
      const selfChecksResponse = await axios.get(`/chapters/self-checks/${novelId.value}`)
      const selfChecks = selfChecksResponse.data.data || []
      const checkMap = {}
      for (const sc of selfChecks) {
        checkMap[sc.chapter_number] = sc
      }
      for (const ch of chapters.value) {
        if (checkMap[ch.chapter_number]) {
          ch.selfCheckRating = checkMap[ch.chapter_number].overall_rating
        }
      }
    } catch (e) {
      console.log('自检结果加载跳过:', e.message)
    }
    
    // 加载角色列表
    const charsResponse = await axios.get('/characters/', {
      params: { novel_id: novelId.value }
    })
    characters.value = charsResponse.data.data || charsResponse.data || []
    console.log('角色数据加载成功:', characters.value.length, '个')
    
  } catch (error) {
    console.error('加载小说详情失败:', error)
    console.error('错误详情:', error.response?.data || error.message)
    showToast('加载失败: ' + (error.response?.data?.detail || error.message), 'error')
  }
}

// 进入编辑器
function enterEditor() {
  router.push({
    path: '/editor',
    query: { novel_id: novelId.value }
  })
}

// 生成下一章
async function generateNextChapter() {
  if (!confirm('确定要使用AI生成下一章吗？这将消耗API额度。')) {
    return
  }
  
  try {
    showToast('正在生成...', 'info')
    
    const nextChapterNum = chapters.value.length + 1
    const lastChapter = chapters.value.length > 0 ? chapters.value[chapters.value.length - 1] : null
    
    const response = await axios.post('/ai/generate-chapter', {
      novel_id: novelId.value,
      chapter_title: `第${nextChapterNum}章`,
      chapter_number: nextChapterNum,
      outline: '',
      previous_chapter: lastChapter ? (lastChapter.content || '').substring(0, 500) : ''
    })
    
    if (response.data.success && response.data.content) {
      const content = response.data.content
      const wordCount = response.data.word_count || content.length
      
      await axios.post('/chapters/', {
        novel_id: novelId.value,
        title: `第${nextChapterNum}章`,
        content: content
      })
      
      showToast('章节生成成功！', 'success')
      await loadNovelDetail()
      
      if (confirm('章节已生成，是否立即查看？')) {
        enterEditor()
      }
    } else {
      showToast('生成失败，请重试', 'error')
    }
    
  } catch (error) {
    console.error('生成章节失败:', error)
    showToast('生成失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
  }
}

// 编辑小说
function editNovel() {
  router.push({
    path: '/novels',
    query: { edit: novelId.value }
  })
}

// 删除小说
async function deleteNovel() {
  if (!confirm(`确定要删除"${novel.value.title}"吗？此操作不可恢复！`)) {
    return
  }
  
  try {
    await axios.delete(`/novels/${novelId.value}`)
    showToast('小说已删除', 'success')
    router.push('/novels')
  } catch (error) {
    console.error('删除失败:', error)
    showToast('删除失败', 'error')
  }
}

// 新建章节
function createNewChapter() {
  enterEditor()
}

// 打开章节
function openChapter(chapter) {
  router.push({
    path: '/editor',
    query: { 
      novel_id: novelId.value,
      chapter_id: chapter.id
    }
  })
}

// 编辑章节
function editChapter(chapter) {
  openChapter(chapter)
}

// 删除章节
async function deleteChapter(chapter) {
  if (!confirm(`确定要删除"${chapter.title}"吗？`)) {
    return
  }
  
  try {
    await axios.delete(`/chapters/${chapter.id}`)
    showToast('章节已删除', 'success')
    await loadNovelDetail()
  } catch (error) {
    console.error('删除失败:', error)
    showToast('删除失败', 'error')
  }
}

// 格式化日期
function formatDate(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

async function viewSelfCheck(chapter) {
  selfCheckLoading.value = true
  selfCheckData.value = null
  showSelfCheckModal.value = true
  
  try {
    const response = await axios.get(`/chapters/self-check/${novelId.value}/${chapter.chapter_number}`)
    if (response.data.has_check && response.data.data) {
      selfCheckData.value = response.data.data
    } else {
      selfCheckData.value = null
    }
  } catch (e) {
    console.error('获取自检结果失败:', e)
    selfCheckData.value = null
  } finally {
    selfCheckLoading.value = false
  }
}

async function runSelfCheck(chapter) {
  if (!confirm(`确定要对第${chapter.chapter_number}章运行AI自检吗？这将消耗API额度。`)) {
    return
  }
  
  selfCheckLoading.value = true
  selfCheckData.value = null
  showSelfCheckModal.value = true
  
  try {
    const response = await axios.post('/ai/self-check', {
      content: chapter.content || '',
      chapter_num: chapter.chapter_number,
      genre: novel.value?.genre || '玄幻'
    })
    
    if (response.data.success) {
      selfCheckData.value = {
        check_result: response.data.check_result,
        overall_rating: response.data.overall_rating || extractRating(response.data.check_result),
        fail_count: response.data.fail_count || 0,
        partial_count: response.data.partial_count || 0,
        pass_count: response.data.pass_count || 0,
        chapter_number: chapter.chapter_number
      }
      chapter.selfCheckRating = selfCheckData.value.overall_rating
      showToast('自检完成', 'success')
    } else {
      showToast('自检失败', 'error')
    }
  } catch (e) {
    console.error('自检失败:', e)
    showToast('自检失败: ' + (e.response?.data?.detail || '未知错误'), 'error')
  } finally {
    selfCheckLoading.value = false
  }
}

function extractRating(text) {
  if (!text) return 'FAIL'
  if (text.includes('PASS') && !text.includes('PARTIAL') && !text.includes('FAIL')) return 'PASS'
  if (text.includes('综合判定')) {
    const section = text.split('综合判定')[1] || ''
    if (section.includes('FAIL')) return 'FAIL'
    if (section.includes('PARTIAL')) return 'PARTIAL'
    if (section.includes('PASS')) return 'PASS'
  }
  const failCount = (text.match(/\bFAIL\b/g) || []).length
  const partialCount = (text.match(/\bPARTIAL\b/g) || []).length
  if (failCount >= 3) return 'FAIL'
  if (failCount >= 1 || partialCount >= 3) return 'PARTIAL'
  return 'PASS'
}

function formatCheckResult(text) {
  if (!text) return ''
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>')
    .replace(/❌/g, '<span style="color:#ff4444">❌</span>')
    .replace(/✓/g, '<span style="color:#44ff44">✓</span>')
    .replace(/\bPASS\b/g, '<span style="color:#4caf50;font-weight:bold">PASS</span>')
    .replace(/\bFAIL\b/g, '<span style="color:#f44336;font-weight:bold">FAIL</span>')
    .replace(/\bPARTIAL\b/g, '<span style="color:#ffc107;font-weight:bold">PARTIAL</span>')
}

onMounted(() => {
  loadNovelDetail()
})
</script>

<style scoped>
.novel-detail {
  animation: fadeIn 0.5s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.breadcrumb {
  margin-bottom: 20px;
  color: var(--ink-light);
  font-size: 14px;
}

.breadcrumb a {
  color: var(--gold-accent);
  text-decoration: none;
}

.breadcrumb a:hover {
  text-decoration: underline;
}

.breadcrumb span {
  margin: 0 8px;
  color: var(--ink-medium);
}

.novel-header {
  display: flex;
  gap: 30px;
  margin-bottom: 20px;
  padding: 30px;
}

.novel-cover {
  flex-shrink: 0;
}

.cover-placeholder {
  width: 150px;
  height: 200px;
  background: linear-gradient(135deg, var(--bg-secondary), var(--bg-tertiary));
  border: 2px solid var(--border-gold);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 64px;
}

.novel-info {
  flex: 1;
}

.novel-info h1 {
  margin-bottom: 15px;
  font-size: 32px;
}

.meta-tags {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
  flex-wrap: wrap;
}

.tag {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 13px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
}

.tag.genre {
  background: rgba(194, 58, 43, 0.15);
  border-color: var(--cinnabar-dark);
  color: var(--cinnabar);
}

.description {
  color: var(--ink-light);
  line-height: 1.8;
  margin-bottom: 20px;
}

.action-buttons {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
}

.btn-danger {
  border-color: #ff4444;
  color: #ff4444;
}

.btn-danger:hover {
  background: rgba(255, 68, 68, 0.1);
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.stat-box {
  text-align: center;
  padding: 20px;
}

.stat-icon {
  font-size: 32px;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 28px;
  color: var(--gold-accent);
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  color: var(--ink-light);
  font-size: 13px;
  letter-spacing: 1px;
}

.section {
  margin-bottom: 20px;
  padding: 25px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  color: var(--cinnabar);
  margin: 0;
  letter-spacing: 1px;
}

.empty-hint {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
  border: 2px dashed var(--border-gold);
  border-radius: 8px;
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.chapter-item {
  display: flex;
  gap: 15px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.chapter-item:hover {
  border-color: var(--gold-accent);
  transform: translateX(5px);
  box-shadow: 0 2px 10px rgba(194, 58, 43, 0.15);
}

.chapter-number {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  background: var(--cinnabar-dark);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  color: var(--paper-light);
}

.chapter-content {
  flex: 1;
}

.chapter-content h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.chapter-preview {
  color: var(--ink-medium);
  font-size: 13px;
  margin: 0 0 8px 0;
  line-height: 1.5;
}

.chapter-meta {
  display: flex;
  gap: 15px;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-actions {
  display: flex;
  gap: 5px;
}

.btn-icon {
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 16px;
  padding: 5px;
  border-radius: 4px;
  transition: background 0.2s;
}

.btn-icon:hover {
  background: rgba(194, 58, 43, 0.15);
}

.character-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 15px;
}

.character-card-mini {
  display: flex;
  gap: 12px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  transition: all 0.3s;
}

.character-card-mini:hover {
  border-color: var(--gold-accent);
  transform: translateY(-3px);
}

.char-avatar {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: bold;
  color: var(--paper-light);
  flex-shrink: 0;
}

.char-info h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.char-role {
  display: inline-block;
  padding: 2px 8px;
  background: rgba(194, 58, 43, 0.15);
  border-radius: 3px;
  font-size: 12px;
  color: var(--cinnabar);
  margin-bottom: 5px;
}

.char-desc {
  margin: 0;
  font-size: 13px;
  color: var(--ink-medium);
  line-height: 1.5;
}

.self-check-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 3px;
  font-size: 11px;
  margin-left: 8px;
  vertical-align: middle;
  letter-spacing: 1px;
}

.self-check-badge.PASS {
  background: rgba(76, 175, 80, 0.2);
  border: 1px solid #4caf50;
  color: #4caf50;
}

.self-check-badge.PARTIAL {
  background: rgba(255, 193, 7, 0.2);
  border: 1px solid #ffc107;
  color: #ffc107;
}

.self-check-badge.FAIL {
  background: rgba(244, 67, 54, 0.2);
  border: 1px solid #f44336;
  color: #f44336;
}

.rating-badge.PASS {
  background: rgba(76, 175, 80, 0.2);
  border: 2px solid #4caf50;
  color: #4caf50;
}

.rating-badge.PARTIAL {
  background: rgba(255, 193, 7, 0.2);
  border: 2px solid #ffc107;
  color: #ffc107;
}

.rating-badge.FAIL {
  background: rgba(244, 67, 54, 0.2);
  border: 2px solid #f44336;
  color: #f44336;
}

.check-stats {
  display: flex;
  gap: 16px;
  margin: 12px 0;
  font-size: 14px;
  font-weight: 600;
}

.stat-pass { color: #4caf50; }
.stat-partial { color: #ffc107; }
.stat-fail { color: #f44336; }

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: fadeIn 0.2s ease;
}

.self-check-modal {
  width: 90%;
  max-width: 700px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h3 {
  margin: 0;
  letter-spacing: 2px;
}

.btn-close {
  background: transparent;
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  cursor: pointer;
  font-size: 16px;
  padding: 4px 10px;
  border-radius: 4px;
  transition: all 0.2s;
}

.btn-close:hover {
  background: rgba(194, 58, 43, 0.2);
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.modal-body {
  padding: 20px;
  overflow-y: auto;
  flex: 1;
}

.self-check-result {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.rating-badge {
  display: inline-block;
  padding: 6px 20px;
  border-radius: 4px;
  font-size: 16px;
  font-weight: bold;
  letter-spacing: 2px;
  text-align: center;
  width: fit-content;
}

.rating-badge.优秀 {
  background: rgba(76, 175, 80, 0.15);
  border: 2px solid #4caf50;
  color: #4caf50;
}

.rating-badge.良好 {
  background: rgba(33, 150, 243, 0.15);
  border: 2px solid #2196f3;
  color: #2196f3;
}

.rating-badge.合格 {
  background: rgba(255, 193, 7, 0.15);
  border: 2px solid #ffc107;
  color: #ffc107;
}

.rating-badge.需修改 {
  background: rgba(244, 67, 54, 0.15);
  border: 2px solid #f44336;
  color: #f44336;
}

.check-text {
  color: var(--paper-white);
  font-size: 14px;
  line-height: 2;
  letter-spacing: 0.5px;
}

.check-text :deep(strong) {
  color: var(--gold-accent);
}

.cinnabar-text {
  color: var(--cinnabar);
}

.loading-state {
  text-align: center;
  padding: 60px;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border-ink);
  border-top-color: var(--gold-accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin: 0 auto 20px;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 768px) {
  .novel-header {
    flex-direction: column;
  }

  .cover-placeholder {
    width: 100%;
    height: 150px;
  }

  .action-buttons {
    flex-direction: column;
  }

  .character-grid {
    grid-template-columns: 1fr;
  }
}
</style>
