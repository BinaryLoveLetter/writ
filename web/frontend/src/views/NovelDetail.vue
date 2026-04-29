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
        <div class="cover-placeholder">💀</div>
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
          <button class="btn-gothic btn-primary" @click="enterEditor" aria-label="进入编辑器">
            ✍️ 进入编辑器
          </button>
          <button class="btn-gothic" @click="generateNextChapter" aria-label="生成下一章">
            🤖 生成下一章
          </button>
          <button class="btn-gothic btn-accent" @click="showFullGenerator = true" aria-label="一键生成全书">
            🚀 一键生成全书
          </button>
          <button class="btn-gothic btn-small" @click="editNovel" aria-label="编辑小说">
            ✏️ 编辑
          </button>
          <button class="btn-gothic btn-small btn-danger" @click="deleteNovel" aria-label="删除小说">
            🗑️ 删除
          </button>
        </div>
      </div>
    </div>

    <!-- 统计信息 -->
    <div class="stats-row">
      <div class="stat-box gothic-card clickable" @click="scrollToSection('chapters')">
        <div class="stat-icon">📝</div>
        <div class="stat-value">{{ chapters.length }}</div>
        <div class="stat-label">章节数 ↓</div>
      </div>
      
      <div class="stat-box gothic-card clickable" @click="scrollToSection('characters')">
        <div class="stat-icon">👥</div>
        <div class="stat-value">{{ characters.length }}</div>
        <div class="stat-label">角色数 ↓</div>
      </div>
      
      <div class="stat-box gothic-card">
        <div class="stat-icon">✍️</div>
        <div class="stat-value">{{ totalWords }}</div>
        <div class="stat-label">总字数</div>
      </div>
    </div>

    <div id="section-chapters" class="section gothic-card">
      <div class="section-header">
        <h3>📜 章节列表</h3>
        <button class="btn-gothic btn-small" @click="createNewChapter" aria-label="新建章节">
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
            <h4>{{ chapter.title }}</h4>
            <p class="chapter-preview">{{ chapter.content?.substring(0, 100) || '暂无内容' }}...</p>
            <div class="chapter-meta">
              <span>字数: {{ chapter.word_count || 0 }}</span>
              <span>更新: {{ formatDate(chapter.updated_at) }}</span>
            </div>
          </div>
          <div class="chapter-actions">
            <button class="btn-icon" @click.stop="editChapter(chapter)" title="编辑" aria-label="编辑章节">
              ✏️
            </button>
            <button class="btn-icon" @click.stop="deleteChapter(chapter)" title="删除" aria-label="删除章节">
              🗑️
            </button>
          </div>
        </div>
      </div>
    </div>

    <div id="section-characters" class="section gothic-card">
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
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from '../utils/axios'
import { useNovelStore } from '../stores/novel'
import { useChapterStore } from '../stores/chapter'
import { useCharacterStore } from '../stores/character'
import { showToast } from '../utils/toast'
import FullNovelGenerator from '../components/FullNovelGenerator.vue'

const route = useRoute()
const router = useRouter()
const novelStore = useNovelStore()
const chapterStore = useChapterStore()
const characterStore = useCharacterStore()

const novelId = computed(() => route.params.id)
const novel = computed(() => novelStore.currentNovel)
const chapters = computed(() => chapterStore.chapters)
const characters = computed(() => characterStore.characters)
const showFullGenerator = ref(false)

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
    const n = await novelStore.fetchNovelById(novelId.value)
    if (n && n.genre && typeof n.genre === 'string') {
      novelStore.currentNovel.genreArray = n.genre.split(',').map(g => g.trim()).filter(g => g)
    }
    await chapterStore.fetchChapters(novelId.value)
    await characterStore.fetchCharacters(novelId.value)
  } catch (error) {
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
    
    const response = await axios.post('/ai/generate-chapter', {
      novel_id: novelId.value,
      creativity: 0.7
    })
    
    showToast('章节生成成功！', 'success')
    
    // 重新加载数据
    await loadNovelDetail()
    
    // 询问是否进入编辑器查看
    if (confirm('章节已生成，是否立即查看？')) {
      enterEditor()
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
    await novelStore.deleteNovel(novelId.value)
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
    await chapterStore.deleteChapter(chapter.id)
    showToast('章节已删除', 'success')
    await loadNovelDetail()
  } catch (error) {
    console.error('删除失败:', error)
    showToast('删除失败', 'error')
  }
}

function scrollToSection(section) {
  const el = document.getElementById(`section-${section}`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

function formatDate(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  })
}

onMounted(() => {
  loadNovelDetail()
})
</script>

<style scoped>
.novel-detail {
  animation: slideUp 0.5s ease-in;
}

.breadcrumb {
  margin-bottom: 20px;
  color: var(--ink-light);
  font-size: 14px;
}

.breadcrumb a {
  color: var(--cinnabar);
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
  border: 2px solid var(--border-cinnabar);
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
  border: 1px solid var(--border-cinnabar);
}

.tag.genre {
  background: rgba(184, 50, 40, 0.2);
  border-color: var(--cinnabar);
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
  color: var(--cinnabar);
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  color: var(--ink-light);
  font-size: 13px;
}

.stat-box.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-box.clickable:hover {
  border-color: var(--cinnabar);
  transform: translateY(-3px);
  box-shadow: var(--shadow-cinnabar);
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
}

.empty-hint {
  text-align: center;
  padding: 40px;
  color: var(--ink-medium);
  border: 2px dashed var(--border-cinnabar);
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
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.chapter-item:hover {
  border-color: var(--cinnabar);
  transform: translateX(5px);
  box-shadow: var(--shadow-cinnabar);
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
  color: var(--paper-white);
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
  background: rgba(184, 50, 40, 0.2);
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
  border: 1px solid var(--border-cinnabar);
  border-radius: 6px;
  transition: all 0.3s;
}

.character-card-mini:hover {
  border-color: var(--cinnabar);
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
  color: var(--paper-white);
  flex-shrink: 0;
}

.char-info h4 {
  margin: 0 0 5px 0;
  color: var(--paper-white);
}

.char-role {
  display: inline-block;
  padding: 2px 8px;
  background: rgba(184, 50, 40, 0.2);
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

.loading-state {
  text-align: center;
  padding: 60px;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border-cinnabar);
  border-top-color: var(--cinnabar);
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
