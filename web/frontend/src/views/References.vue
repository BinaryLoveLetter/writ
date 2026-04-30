<template>
  <div class="references-page">
    <h2 class="title-gothic">📖 参考数据库</h2>
    
    <div class="search-bar gothic-card" style="margin: 20px 0;">
      <input 
        v-model="searchQuery"
        @input="handleSearch"
        class="input-gothic" 
        placeholder="🔍 搜索关键词，如：霸道总裁、复仇、穿越..."
        style="width: 100%;"
      />
    </div>

    <div style="margin-bottom: 20px; display: flex; gap: 10px; flex-wrap: wrap;">
      <button class="btn-gothic btn-small" @click="loadPopular">
        🔥 热门参考
      </button>
      <button class="btn-gothic btn-small" @click="showAddDialog = true">
        ➕ 添加参考
      </button>
      <button class="btn-gothic btn-small" @click="showImportDialog = true" style="border-color: #4caf50;">
        📂 批量导入
      </button>
      <button class="btn-gothic btn-small" @click="triggerFileUpload" style="border-color: #2196f3;">
        📄 上传TXT
      </button>
      <input 
        ref="fileInput"
        type="file" 
        multiple 
        accept=".txt"
        style="display: none;"
        @change="handleFileUpload"
      />
      <span v-if="importing" class="import-status">⏳ 导入中...</span>
    </div>

    <div v-if="loading" class="loading-container">
      <div class="loading-gothic"></div>
    </div>
    
    <EmptyState v-else-if="references.length === 0"
      icon="📖"
      title="尚无典籍"
      description="点击「批量导入」或「上传TXT」添入藏书阁"
    />
    
    <div v-else class="reference-grid">
      <div 
        v-for="ref in references" 
        :key="ref.id"
        class="reference-card gothic-card"
      >
        <div class="card-header">
          <h3>{{ ref.title }}</h3>
          <button class="delete-btn" @click="deleteReference(ref.id)" title="删除">✕</button>
        </div>
        <p class="ref-author">{{ ref.author || '匿名' }}</p>
        <div class="ref-stats" v-if="ref.word_count || ref.chapter_count">
          <span v-if="ref.word_count">📝 {{ (ref.word_count / 10000).toFixed(1) }}万字</span>
          <span v-if="ref.chapter_count">📖 {{ ref.chapter_count }}章</span>
          <span v-if="ref.style_notes">
            <span v-if="isDeepAnalyzed(ref)" class="deep-analyzed-badge">🔬 已深挖</span>
            <span v-else>🎨 {{ ref.style_notes }}</span>
          </span>
        </div>
        <p class="ref-summary">{{ (ref.summary || '暂无简介').substring(0, 200) }}{{ (ref.summary || '').length > 200 ? '...' : '' }}</p>
        <div class="ref-meta">
          <span v-if="ref.plot_types" class="tag">📚 {{ ref.plot_types }}</span>
          <span v-if="ref.tags" class="tag">🏷️ {{ ref.tags }}</span>
        </div>
        <div class="card-actions">
          <button class="preview-btn" @click="previewReference(ref)">👁️ 预览</button>
          <button 
            v-if="ref.full_text || ref.word_count > 0" 
            class="analyze-btn" 
            :class="{ analyzing: analyzingRefId === ref.id }"
            @click="deepAnalyze(ref)"
            :disabled="analyzingRefId === ref.id"
          >
            {{ analyzingRefId === ref.id ? '⏳ 深挖中...' : (isDeepAnalyzed(ref) ? '🔬 重新深挖' : '🔬 深挖风格') }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="showAddDialog" class="modal-overlay" @click.self="showAddDialog = false" @keydown.escape="showAddDialog = false">
      <div class="modal-content gothic-card" role="dialog" aria-modal="true" aria-label="添加参考作品">
        <h3 class="cinnabar-text" style="margin-bottom: 20px;">添加参考作品</h3>
        
        <div class="form-group">
          <label>标题 *</label>
          <input v-model="newRef.title" class="input-gothic" placeholder="作品标题" />
        </div>
        <div class="form-group">
          <label>作者</label>
          <input v-model="newRef.author" class="input-gothic" placeholder="作者名" />
        </div>
        <div class="form-group">
          <label>剧情类型</label>
          <input v-model="newRef.plot_types" class="input-gothic" placeholder="例如：都市,言情,复仇" />
        </div>
        <div class="form-group">
          <label>标签</label>
          <input v-model="newRef.tags" class="input-gothic" placeholder="例如：甜宠,虐恋,爽文" />
        </div>
        <div class="form-group">
          <label>简介</label>
          <textarea v-model="newRef.summary" class="input-gothic" rows="3" placeholder="作品简介..."></textarea>
        </div>
        
        <div class="modal-actions">
          <button class="btn-gothic" @click="addReference">添加</button>
          <button class="btn-gothic" @click="showAddDialog = false" style="border-color: var(--ink-medium);">取消</button>
        </div>
      </div>
    </div>

    <div v-if="showImportDialog" class="modal-overlay" @click.self="showImportDialog = false" @keydown.escape="showImportDialog = false">
      <div class="modal-content gothic-card" role="dialog" aria-modal="true" aria-label="批量导入">
        <h3 class="cinnabar-text" style="margin-bottom: 20px;">📂 批量导入参考网文</h3>
        
        <div class="import-tabs">
          <button 
            :class="['tab-btn', { active: importTab === 'json' }]"
            @click="importTab = 'json'"
          >📋 JSON导入</button>
          <button 
            :class="['tab-btn', { active: importTab === 'txt' }]"
            @click="importTab = 'txt'"
          >📄 TXT文件上传</button>
        </div>

        <div v-if="importTab === 'json'" class="import-section">
          <p class="import-hint">
            将网文数据以JSON数组格式粘贴到下方，每条包含 title（必填）、author、plot_types、tags、summary 字段。
          </p>
          <textarea 
            v-model="jsonImportData" 
            class="input-gothic import-textarea"
            rows="10"
            placeholder='[
  {
    "title": "斗破苍穹",
    "author": "天蚕土豆",
    "plot_types": "玄幻,热血",
    "tags": "废柴逆袭,升级流",
    "summary": "三十年河东三十年河西，莫欺少年穷..."
  }
]'
          ></textarea>
          <div class="modal-actions">
            <button class="btn-gothic" @click="batchImportJson" :disabled="!jsonImportData.trim()">🚀 导入</button>
            <button class="btn-gothic" @click="showImportDialog = false" style="border-color: var(--ink-medium);">取消</button>
          </div>
        </div>

        <div v-if="importTab === 'txt'" class="import-section">
          <p class="import-hint">
            选择一个或多个 .txt 文件，系统会自动从文件名和内容提取标题和摘要。支持批量选择。
          </p>
          <div class="upload-area" @click="triggerBatchUpload" @dragover.prevent @drop.prevent="handleDrop">
            <input ref="batchFileInput" type="file" multiple accept=".txt" style="display: none;" @change="handleBatchUpload" />
            <p class="upload-icon">📁</p>
            <p>点击选择文件 或 拖拽文件到此处</p>
            <p class="upload-hint">支持 .txt 格式，可多选</p>
          </div>
          <div v-if="uploadResults.length > 0" class="upload-results">
            <h4>导入结果：</h4>
            <div v-for="(result, index) in uploadResults" :key="index" :class="['result-item', result.success ? 'success' : 'fail']">
              <span>{{ result.success ? '✅' : '❌' }} {{ result.filename || result.title }}</span>
              <span class="result-msg">{{ result.message }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showPreviewDialog" class="modal-overlay" @click.self="showPreviewDialog = false" @keydown.escape="showPreviewDialog = false">
      <div class="modal-content gothic-card preview-modal" role="dialog" aria-modal="true" aria-label="预览">
        <div class="preview-header">
          <h3>📖 {{ previewRef?.title }}</h3>
          <button class="close-btn" @click="showPreviewDialog = false" aria-label="关闭预览">×</button>
        </div>
        <div class="preview-meta">
          <span v-if="previewRef?.author">✍️ {{ previewRef.author }}</span>
          <span v-if="previewRef?.word_count">📝 {{ (previewRef.word_count / 10000).toFixed(1) }}万字</span>
          <span v-if="previewRef?.chapter_count">📖 {{ previewRef.chapter_count }}章</span>
          <span v-if="previewRef?.style_notes">🎨 {{ previewRef.style_notes }}</span>
          <span v-if="previewRef?.plot_types">📚 {{ previewRef.plot_types }}</span>
        </div>
        <div class="preview-content">
          <pre>{{ previewText }}</pre>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject, computed } from 'vue'
import axios from '../utils/axios'
import { useReferenceStore } from '../stores/reference'
import EmptyState from '../components/EmptyState.vue'

const toast = inject('toast')
const referenceStore = useReferenceStore()

const references = computed(() => referenceStore.references)
const loading = computed(() => referenceStore.loading)
const searchQuery = ref('')
const showAddDialog = ref(false)
const showImportDialog = ref(false)
const showPreviewDialog = ref(false)
const importing = ref(false)
const importTab = ref('json')
const jsonImportData = ref('')
const uploadResults = ref([])
const fileInput = ref(null)
const batchFileInput = ref(null)
const previewRef = ref(null)
const previewText = ref('')
const analyzingRefId = ref(null)

const newRef = ref({
  title: '',
  author: '',
  plot_types: '',
  tags: '',
  summary: ''
})

let searchTimer = null

onMounted(() => {
  referenceStore.fetchReferences()
})

async function loadReferences() {
  await referenceStore.fetchReferences()
}

async function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer)
  
  searchTimer = setTimeout(async () => {
    if (!searchQuery.value.trim()) {
      referenceStore.fetchReferences()
      return
    }
    
    try {
      const response = await axios.post('/references/smart-search', {
        query: searchQuery.value,
        limit: 20
      })
      referenceStore.references = response.data.data
      if (toast) toast(`找到 ${response.data.total} 个相关参考`, 'success')
    } catch (error) {
      console.error('搜索失败:', error)
      if (toast) toast('搜索失败', 'error')
    }
  }, 500)
}

async function loadPopular() {
  try {
    const response = await axios.get('/references/popular?limit=20')
    referenceStore.references = response.data.data
    if (toast) toast('已加载热门参考', 'success')
  } catch (error) {
    if (toast) toast('加载失败', 'error')
  }
}

async function addReference() {
  if (!newRef.value.title) {
    if (toast) toast('请输入标题', 'warning')
    return
  }
  
  try {
    await referenceStore.addReference(newRef.value)
    showAddDialog.value = false
    resetForm()
    if (toast) toast('参考添加成功！', 'success')
  } catch (error) {
    console.error('添加失败:', error)
    if (toast) toast('添加失败', 'error')
  }
}

async function deleteReference(refId) {
  if (!confirm('确定要删除此参考作品吗？')) return
  
  try {
    await referenceStore.deleteReference(refId)
    if (toast) toast('已删除', 'success')
  } catch (error) {
    if (toast) toast('删除失败', 'error')
  }
}

async function previewReference(ref) {
  previewRef.value = ref
  showPreviewDialog.value = true
  
  try {
    const response = await axios.get(`/references/${ref.id}`)
    const data = response.data.data
    previewText.value = data.full_text || data.key_plots || data.summary || '暂无内容'
  } catch (error) {
    previewText.value = ref.summary || ref.key_plots || '暂无内容'
  }
}

async function batchImportJson() {
  if (!jsonImportData.value.trim()) return
  
  try {
    const items = JSON.parse(jsonImportData.value)
    if (!Array.isArray(items)) {
      if (toast) toast('数据格式错误：需要JSON数组', 'error')
      return
    }
    
    importing.value = true
    const response = await axios.post('/references/batch-import', items)
    const d = response.data.data
    
    if (toast) toast(d.message, d.fail_count > 0 ? 'warning' : 'success')
    
    if (d.errors && d.errors.length > 0) {
      console.warn('导入错误:', d.errors)
    }
    
    jsonImportData.value = ''
    showImportDialog.value = false
    loadReferences()
  } catch (error) {
    console.error('批量导入失败:', error)
    if (error instanceof SyntaxError) {
      if (toast) toast('JSON格式错误，请检查语法', 'error')
    } else {
      if (toast) toast('导入失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
    }
  } finally {
    importing.value = false
  }
}

function triggerFileUpload() {
  fileInput.value?.click()
}

async function handleFileUpload(event) {
  const files = event.target.files
  if (!files || files.length === 0) return
  
  importing.value = true
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  
  try {
    const response = await axios.post('/references/batch-upload-txt', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    if (toast) toast(response.data.data.message, response.data.data.fail_count > 0 ? 'warning' : 'success')
    loadReferences()
  } catch (error) {
    console.error('上传失败:', error)
    if (toast) toast('上传失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
  } finally {
    importing.value = false
    event.target.value = ''
  }
}

function triggerBatchUpload() {
  batchFileInput.value?.click()
}

async function handleBatchUpload(event) {
  const files = event.target.files
  if (!files || files.length === 0) return
  
  importing.value = true
  uploadResults.value = []
  
  const formData = new FormData()
  for (const file of files) {
    formData.append('files', file)
  }
  
  try {
    const response = await axios.post('/references/batch-upload-txt', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    
    uploadResults.value = response.data.data.results || []
    if (toast) toast(response.data.data.message, response.data.data.fail_count > 0 ? 'warning' : 'success')
    loadReferences()
  } catch (error) {
    console.error('上传失败:', error)
    if (toast) toast('上传失败', 'error')
  } finally {
    importing.value = false
    event.target.value = ''
  }
}

function handleDrop(event) {
  const files = event.dataTransfer?.files
  if (!files || files.length === 0) return
  
  const formData = new FormData()
  for (const file of files) {
    if (file.name.endsWith('.txt')) {
      formData.append('files', file)
    }
  }
  
  if (!formData.has('files')) {
    if (toast) toast('请上传 .txt 文件', 'warning')
    return
  }
  
  importing.value = true
  uploadResults.value = []
  
  axios.post('/references/batch-upload-txt', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }).then(response => {
    uploadResults.value = response.data.data.results || []
    if (toast) toast(response.data.data.message, response.data.data.fail_count > 0 ? 'warning' : 'success')
    loadReferences()
  }).catch(error => {
    if (toast) toast('上传失败', 'error')
  }).finally(() => {
    importing.value = false
  })
}

function resetForm() {
  newRef.value = {
    title: '',
    author: '',
    plot_types: '',
    tags: '',
    summary: ''
  }
}

function isDeepAnalyzed(ref) {
  if (!ref.style_notes) return false
  try {
    const parsed = JSON.parse(ref.style_notes)
    return !!(parsed.language_style || parsed.rhythm || parsed.plot_patterns)
  } catch {
    return false
  }
}

async function deepAnalyze(ref) {
  analyzingRefId.value = ref.id
  try {
    const response = await axios.post(`/references/deep-analyze/${ref.id}`)
    if (response.data.success) {
      const d = response.data.data
      toast(d.message, 'success')
      ref.style_notes = JSON.stringify(d.analysis)
    }
  } catch (error) {
    console.error('深度分析失败:', error)
    toast('深度分析失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
  } finally {
    analyzingRefId.value = null
  }
}
</script>

<style scoped>
.references-page {
  animation: fadeIn 0.6s ease-in;
}



.loading-container {
  display: flex;
  justify-content: center;
  padding: 60px;
}

.reference-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.reference-card {
  transition: all 0.3s;
  position: relative;
}

.reference-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 24px rgba(194, 58, 43, 0.25), 0 0 1px var(--gold-accent);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.card-header h3 {
  color: var(--paper-white);
  margin-bottom: 10px;
  font-size: 18px;
  flex: 1;
  letter-spacing: 1px;
}

.delete-btn {
  background: none;
  border: none;
  color: var(--ink-medium);
  font-size: 16px;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
  transition: all 0.2s;
}

.delete-btn:hover {
  color: #ff4444;
  background: rgba(255, 0, 0, 0.1);
}

.ref-author {
  color: var(--cinnabar);
  font-size: 14px;
  margin-bottom: 10px;
}

.ref-summary {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 15px;
  min-height: 40px;
}

.ref-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.tag {
  background: rgba(194, 58, 43, 0.15);
  color: var(--ink-light);
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
  border: 1px solid var(--border-gold);
}

.btn-small {
  padding: 10px 20px;
  font-size: 14px;
}

.import-status {
  color: var(--cinnabar);
  font-size: 14px;
  display: flex;
  align-items: center;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 700px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  letter-spacing: 1px;
}

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--border-ink);
}

.import-tabs {
  display: flex;
  gap: 0;
  margin-bottom: 20px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  overflow: hidden;
}

.tab-btn {
  flex: 1;
  padding: 12px 20px;
  background: var(--bg-dark);
  border: none;
  color: var(--ink-light);
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.tab-btn:hover {
  background: rgba(194, 58, 43, 0.1);
  color: var(--paper-white);
}

.tab-btn.active {
  background: var(--cinnabar);
  color: white;
}

.import-section {
  min-height: 200px;
}

.import-hint {
  color: var(--ink-light);
  font-size: 13px;
  margin-bottom: 16px;
  line-height: 1.6;
}

.import-textarea {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.5;
}

.upload-area {
  border: 2px dashed var(--border-gold);
  border-radius: 8px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  color: var(--ink-light);
}

.upload-area:hover {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.05);
}

.upload-icon {
  font-size: 48px;
  margin: 0 0 10px 0;
}

.upload-hint {
  font-size: 12px;
  color: var(--ink-light);
  margin-top: 8px;
}

.upload-results {
  margin-top: 20px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  padding: 16px;
  max-height: 200px;
  overflow-y: auto;
}

.upload-results h4 {
  color: var(--cinnabar);
  margin: 0 0 12px 0;
  letter-spacing: 1px;
}

.result-item {
  padding: 6px 0;
  font-size: 13px;
  display: flex;
  justify-content: space-between;
}

.result-item.success {
  color: #4caf50;
}

.result-item.fail {
  color: #ff4444;
}

.result-msg {
  color: var(--ink-light);
  font-size: 12px;
}

.ref-stats {
  display: flex;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--ink-light);
}

.card-actions {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-gold);
}

.preview-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  padding: 4px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
}

.preview-btn:hover {
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.analyze-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--gold-light);
  padding: 4px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
  font-family: var(--font-primary);
}

.analyze-btn:hover:not(:disabled) {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.analyze-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.analyze-btn.analyzing {
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 0.6; }
  50% { opacity: 1; }
}

.deep-analyzed-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 8px;
  background: rgba(212, 168, 67, 0.15);
  border: 1px solid var(--gold-accent);
  border-radius: 3px;
  color: var(--gold-light);
  font-size: 11px;
  letter-spacing: 1px;
}

.preview-modal {
  max-width: 900px;
  width: 95%;
  max-height: 90vh;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-gold);
}

.preview-header h3 {
  color: var(--cinnabar);
  margin: 0;
  letter-spacing: 1px;
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.preview-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  color: var(--ink-light);
  font-size: 13px;
}

.preview-content {
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  padding: 20px;
  max-height: 60vh;
  overflow-y: auto;
}

.preview-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.8;
  color: var(--paper-white);
  margin: 0;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}
</style>
