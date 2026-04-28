<template>
  <div class="novels-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <h2 class="title-gothic">📚 我的小说</h2>
      <button class="btn-gothic" @click="showCreateDialog = true">
        ✨ 创建新小说
      </button>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>

    <!-- 空状态 -->
    <div v-else-if="novels.length === 0" class="empty-state gothic-card">
      <p style="text-align: center; color: var(--ink-medium); padding: 60px 20px;">
        尚无书卷，点击上方按钮开卷创作...
      </p>
    </div>

    <!-- 小说列表 -->
    <div v-else class="novel-grid">
      <div 
        v-for="novel in novels" 
        :key="novel.id"
        class="novel-card gothic-card"
        @click="viewNovel(novel)"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 10px;">{{ novel.title }}</h3>
        <p style="color: var(--ink-light); font-size: 14px; margin-bottom: 15px;">
          作者: {{ novel.author || '未设置' }}
        </p>
        <div class="novel-meta">
          <div class="genre-tags-display">
            <span 
              v-for="(genre, index) in getGenreList(novel.genre)" 
              :key="index"
              class="genre-tag-small"
            >
              {{ genre }}
            </span>
          </div>
          <span class="date">{{ formatDate(novel.created_at) }}</span>
        </div>
        <div class="card-actions" @click.stop>
          <button class="btn-small" @click="editNovel(novel)">✏️ 编辑</button>
          <button class="btn-small btn-delete" @click="confirmDelete(novel)">️ 删除</button>
        </div>
      </div>
    </div>

    <!-- 创建对话框 -->
    <div v-if="showCreateDialog" class="modal-overlay" @click.self="closeDialog">
      <div class="modal-content gothic-card">
        <h3 class="cinnabar-text" style="margin-bottom: 20px;">✨ 创建新小说</h3>
        
        <div class="form-group">
          <label>标题 *</label>
          <input 
            v-model="createForm.title" 
            class="input-gothic" 
            placeholder="输入小说标题..."
            @keyup.enter="createNovel"
          />
        </div>
        
        <div class="form-group">
          <label>作者</label>
          <input 
            v-model="createForm.author" 
            class="input-gothic" 
            placeholder="您的笔名..."
          />
        </div>
        
        <div class="form-group">
          <label>类型（可多选，也可自定义输入）</label>
          <div class="genre-selector">
            <!-- 预设类型标签 -->
            <div class="genre-tags">
              <span 
                v-for="genre in presetGenres" 
                :key="genre.value"
                class="genre-tag"
                :class="{ selected: createForm.genres.includes(genre.value) }"
                @click="toggleGenre(genre.value)"
              >
                {{ genre.label }}
              </span>
            </div>
            
            <!-- 自定义输入 -->
            <div class="custom-genre-input">
              <input 
                v-model="customGenre" 
                class="input-gothic" 
                placeholder="输入自定义类型（如：赛博朋克、废土...）"
                @keyup.enter="addCustomGenre"
              />
              <button class="btn-small" @click="addCustomGenre" style="margin-left: 8px;">
                ➕ 添加
              </button>
            </div>
            
            <!-- 已选类型显示 -->
            <div v-if="createForm.genres.length > 0" class="selected-genres">
              <span>已选：</span>
              <span 
                v-for="(genre, index) in createForm.genres" 
                :key="index"
                class="selected-tag"
              >
                {{ genre }}
                <button class="remove-btn" @click="removeGenre(index)">×</button>
              </span>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button class="btn-gothic" @click="createNovel" :disabled="!createForm.title.trim()">
            ✨ 创建
          </button>
          <button class="btn-gothic" @click="closeDialog" style="border-color: var(--ink-medium);">
            取消
          </button>
        </div>
      </div>
    </div>

    <!-- 编辑对话框 -->
    <div v-if="showEditDialog" class="modal-overlay" @click.self="closeDialog">
      <div class="modal-content gothic-card">
        <h3 class="cinnabar-text" style="margin-bottom: 20px;">✏️ 编辑小说</h3>
        
        <div class="form-group">
          <label>标题 *</label>
          <input 
            v-model="currentNovel.title" 
            class="input-gothic" 
            placeholder="输入小说标题..."
          />
        </div>
        
        <div class="form-group">
          <label>作者</label>
          <input 
            v-model="currentNovel.author" 
            class="input-gothic" 
            placeholder="您的笔名..."
          />
        </div>
        
        <div class="form-group">
          <label>类型（可多选）</label>
          <div class="genre-selector">
            <!-- 预设类型标签 -->
            <div class="genre-tags">
              <span 
                v-for="genre in presetGenres" 
                :key="genre.value"
                class="genre-tag"
                :class="{ selected: currentNovel.genres && currentNovel.genres.includes(genre.value) }"
                @click="toggleEditGenre(genre.value)"
              >
                {{ genre.label }}
              </span>
            </div>
            
            <!-- 自定义输入 -->
            <div class="custom-genre-input">
              <input 
                v-model="customEditGenre" 
                class="input-gothic" 
                placeholder="输入自定义类型..."
                @keyup.enter="addCustomEditGenre"
              />
              <button class="btn-small" @click="addCustomEditGenre">➕ 添加</button>
            </div>
            
            <!-- 已选类型显示 -->
            <div v-if="currentNovel.genres && currentNovel.genres.length > 0" class="selected-genres">
              <span>已选：</span>
              <span v-for="(genre, index) in currentNovel.genres" :key="index" class="selected-tag">
                {{ genre }}
                <button class="remove-btn" @click="removeEditGenre(index)">×</button>
              </span>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button class="btn-gothic" @click="updateNovel" :disabled="!currentNovel.title.trim()">
             保存
          </button>
          <button class="btn-gothic" @click="closeDialog" style="border-color: var(--ink-medium);">
            取消
          </button>
        </div>
      </div>
    </div>

    <!-- 删除确认对话框 -->
    <div v-if="showDeleteDialog" class="modal-overlay" @click.self="showDeleteDialog = false">
      <div class="modal-content gothic-card" style="max-width: 400px;">
        <h3 class="cinnabar-text" style="margin-bottom: 15px;">⚠️ 确认删除</h3>
        <p style="color: var(--ink-light); margin-bottom: 25px; line-height: 1.6;">
          确定要删除《{{ deleteTarget?.title }}》吗？<br>
          此操作不可恢复！
        </p>
        <div class="modal-actions">
          <button class="btn-gothic" @click="deleteNovel" style="background: var(--cinnabar-dark);">
            🗑️ 确认删除
          </button>
          <button class="btn-gothic" @click="showDeleteDialog = false" style="border-color: var(--ink-medium);">
            取消
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()

const toast = inject('toast')

const novels = ref([])
const loading = ref(false)
const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const showDeleteDialog = ref(false)
const currentNovel = ref({})
const deleteTarget = ref(null)

// 创建表单数据
const createForm = ref({
  title: '',
  author: '',
  genres: []  // 改为数组，支持多类型
})

// 自定义类型输入
const customGenre = ref('')
const customEditGenre = ref('')

const presetGenres = [
  { value: 'urban', label: '都市' },
  { value: 'ceo', label: '霸道总裁' },
  { value: 'romance', label: '言情' },
  { value: 'fantasy', label: '玄幻' },
  { value: 'historical', label: '历史' },
  { value: 'sci_fi', label: '科幻' },
  { value: 'horror', label: '恐怖' },
  { value: 'wuxia', label: '武侠' },
  { value: 'xianxia', label: '仙侠' },
  { value: 'cyberpunk', label: '赛博朋克' },
  { value: 'apocalypse', label: '末世废土' },
  { value: 'system', label: '系统流' },
  { value: 'rebirth', label: '重生' }
]

onMounted(() => {
  loadNovels()
})

async function loadNovels() {
  loading.value = true
  try {
    const response = await axios.get('/api/novels/')
    // 兼容不同的API响应格式
    novels.value = response.data.data || response.data || []
  } catch (error) {
    console.error('加载失败:', error)
    if (toast) toast('加载小说列表失败', 'error')
  } finally {
    loading.value = false
  }
}

async function createNovel() {
  if (!createForm.value.title.trim()) {
    if (toast) toast('请输入标题', 'warning')
    return
  }
  
  if (createForm.value.genres.length === 0) {
    if (toast) toast('请至少选择一个类型', 'warning')
    return
  }
  
  try {
    // 将genres数组转换为逗号分隔的字符串
    const novelData = {
      ...createForm.value,
      genre: createForm.value.genres.join(',')  // 后端存储为字符串
    }
    delete novelData.genres  // 删除临时字段
    
    await axios.post('/api/novels/', novelData)
    showCreateDialog.value = false
    resetCreateForm()
    loadNovels()
    if (toast) toast('小说创建成功！', 'success')
  } catch (error) {
    console.error('创建失败:', error)
    if (toast) toast('创建失败，请重试', 'error')
  }
}

// 切换类型选择
function toggleGenre(genreValue) {
  const index = createForm.value.genres.indexOf(genreValue)
  if (index > -1) {
    createForm.value.genres.splice(index, 1)  // 取消选择
  } else {
    createForm.value.genres.push(genreValue)  // 添加选择
  }
}

// 添加自定义类型
function addCustomGenre() {
  const trimmed = customGenre.value.trim()
  if (!trimmed) return
  
  // 检查是否已存在
  if (!createForm.value.genres.includes(trimmed)) {
    createForm.value.genres.push(trimmed)
  }
  
  customGenre.value = ''  // 清空输入
}

// 移除已选类型
function removeGenre(index) {
  createForm.value.genres.splice(index, 1)
}

// 编辑对话框类型操作
function toggleEditGenre(genreValue) {
  if (!currentNovel.value.genres) {
    currentNovel.value.genres = []
  }
  const index = currentNovel.value.genres.indexOf(genreValue)
  if (index > -1) {
    currentNovel.value.genres.splice(index, 1)
  } else {
    currentNovel.value.genres.push(genreValue)
  }
}

function addCustomEditGenre() {
  const trimmed = customEditGenre.value.trim()
  if (!trimmed) return
  
  if (!currentNovel.value.genres) {
    currentNovel.value.genres = []
  }
  
  if (!currentNovel.value.genres.includes(trimmed)) {
    currentNovel.value.genres.push(trimmed)
  }
  
  customEditGenre.value = ''
}

function removeEditGenre(index) {
  if (currentNovel.value.genres) {
    currentNovel.value.genres.splice(index, 1)
  }
}

// 重置创建表单
function resetCreateForm() {
  createForm.value = {
    title: '',
    author: '',
    genres: []
  }
  customGenre.value = ''
}

function editNovel(novel) {
  currentNovel.value = { ...novel }
  // 将字符串类型转换为数组
  if (novel.genre && typeof novel.genre === 'string') {
    currentNovel.value.genres = novel.genre.split(',').map(g => g.trim()).filter(g => g)
  } else if (Array.isArray(novel.genre)) {
    currentNovel.value.genres = [...novel.genre]
  } else {
    currentNovel.value.genres = []
  }
  showEditDialog.value = true
}

async function updateNovel() {
  if (!currentNovel.value.title.trim()) {
    if (toast) toast('请输入标题', 'warning')
    return
  }
  
  if (!currentNovel.value.genres || currentNovel.value.genres.length === 0) {
    if (toast) toast('请至少选择一个类型', 'warning')
    return
  }
  
  try {
    // 将genres数组转换为逗号分隔的字符串
    const updateData = {
      ...currentNovel.value,
      genre: currentNovel.value.genres.join(',')
    }
    delete updateData.genres
    
    await axios.put(`/api/novels/${currentNovel.value.id}`, updateData)
    showEditDialog.value = false
    loadNovels()
    if (toast) toast('小说更新成功！', 'success')
  } catch (error) {
    console.error('更新失败:', error)
    if (toast) toast('更新失败，请重试', 'error')
  }
}

function viewNovel(novel) {
  router.push(`/novels/${novel.id}`)
}

function confirmDelete(novel) {
  deleteTarget.value = novel
  showDeleteDialog.value = true
}

async function deleteNovel() {
  if (!deleteTarget.value) return
  
  try {
    await axios.delete(`/api/novels/${deleteTarget.value.id}`)
    showDeleteDialog.value = false
    deleteTarget.value = null
    loadNovels()
    if (toast) toast('小说已删除', 'success')
  } catch (error) {
    console.error('删除失败:', error)
    if (toast) toast('删除失败，请重试', 'error')
  }
}

function closeDialog() {
  showCreateDialog.value = false
  showEditDialog.value = false
  showDeleteDialog.value = false
  customEditGenre.value = ''  // 清理自定义输入
}

function getGenreLabel(genre) {
  const labels = {
    'urban': '都市',
    'ceo': '霸道总裁',
    'romance': '言情',
    'fantasy': '玄幻',
    'historical': '历史',
    'sci_fi': '科幻',
    'horror': '恐怖',
    'wuxia': '武侠',
    'xianxia': '仙侠'
  }
  return labels[genre] || genre
}

function formatDate(dateStr) {
  if (!dateStr) return '未知'
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

// 将逗号分隔的类型字符串转换为数组
function getGenreList(genreStr) {
  if (!genreStr) return []
  return genreStr.split(',').map(g => g.trim()).filter(g => g)
}
</script>

<style scoped>
.novels-page {
  animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.loading-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 80px;
}

.empty-state {
  text-align: center;
  padding: 40px;
}

.novel-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.novel-card {
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
}

.novel-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(194, 58, 43, 0.25), 0 0 1px var(--gold-accent);
}

.novel-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.genre-tags-display {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex: 1;
}

.genre-tag-small {
  padding: 2px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 11px;
}

.genre-tag {
  background: rgba(194, 58, 43, 0.2);
  color: var(--cinnabar);
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  border: 1px solid var(--border-gold);
}

.date {
  color: var(--ink-medium);
  font-size: 12px;
}

.card-actions {
  display: flex;
  gap: 10px;
  padding-top: 15px;
  border-top: 1px solid var(--border-ink);
}

.btn-small {
  flex: 1;
  padding: 8px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
}

.btn-small:hover {
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-color: var(--cinnabar);
}

.btn-delete:hover {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar-glow);
}

.genre-selector {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.genre-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.genre-tag {
  padding: 6px 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  color: var(--ink-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.3s;
  user-select: none;
}

.genre-tag:hover {
  border-color: var(--cinnabar);
  color: var(--paper-white);
}

.genre-tag.selected {
  background: var(--cinnabar-dark);
  border-color: var(--cinnabar);
  color: var(--paper-light);
}

.custom-genre-input {
  display: flex;
  align-items: center;
}

.selected-genres {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  padding: 8px;
  background: var(--bg-tertiary);
  border-radius: 4px;
  min-height: 40px;
}

.selected-genres > span:first-child {
  color: var(--ink-medium);
  font-size: 13px;
}

.selected-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: var(--cinnabar-dark);
  color: var(--paper-light);
  border-radius: 3px;
  font-size: 12px;
}

.remove-btn {
  background: none;
  border: none;
  color: var(--paper-light);
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  padding: 0;
  width: 16px;
  height: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  transition: background 0.2s;
}

.remove-btn:hover {
  background: rgba(0, 0, 0, 0.3);
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(5px);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  animation: fadeIn 0.3s;
}

.modal-content {
  max-width: 500px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
  animation: slideUp 0.3s;
}

@keyframes slideUp {
  from { transform: translateY(50px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 1px;
}

.input-gothic {
  width: 100%;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  color: var(--paper-white);
  border-radius: 4px;
  font-size: 14px;
  transition: all 0.3s;
}

.input-gothic:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 0 3px rgba(212, 168, 67, 0.1);
}

.input-gothic::placeholder {
  color: var(--ink-medium);
}

select.input-gothic {
  cursor: pointer;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 25px;
}

.btn-gothic {
  padding: 10px 20px;
  background: var(--cinnabar-dark);
  border: 1px solid var(--cinnabar);
  color: var(--paper-light);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-gothic:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 5px 15px rgba(194, 58, 43, 0.35);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}
</style>
