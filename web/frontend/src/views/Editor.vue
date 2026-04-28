<template>
  <div class="editor-page">
    <h2 class="title-gothic">✍️ 创作编辑器</h2>
    
    <div class="editor-layout">
      <!-- 左侧大纲 -->
      <aside class="outline-panel gothic-card">
        <h3>📋 章节大纲</h3>
        <div class="chapter-list">
          <div v-for="i in 5" :key="i" class="chapter-item">
            <span>第{{ i }}章</span>
          </div>
        </div>
      </aside>
      
      <!-- 中间编辑区 -->
      <main class="editor-main">
        <div class="editor-container gothic-card">
          <textarea 
            v-model="content"
            class="editor-textarea"
            placeholder="在这里开始您的创作...&#10;&#10;让文字流淌，让故事诞生... 🩸"
          ></textarea>
          
          <div class="editor-stats">
            <span>字数: {{ content.length }}</span>
            <span>段落: {{ paragraphs }}</span>
          </div>
          
          <div class="editor-actions">
            <button class="btn-gothic" @click="saveContent">💾 保存</button>
            <button class="btn-gothic" @click="showAIPanel = !showAIPanel">
              🤖 AI助手
            </button>
          </div>
        </div>
      </main>
      
      <!-- 右侧AI助手 -->
      <aside v-if="showAIPanel" class="ai-panel gothic-card">
        <h3>🤖 AI助手</h3>
        
        <div class="ai-actions">
          <button class="btn-gothic btn-small" @click="generateChapter">
            ✨ 生成章节
          </button>
          <button class="btn-gothic btn-small" @click="suggestContinuation">
            💡 续写建议
          </button>
          <button class="btn-gothic btn-small" @click="checkConsistency">
            🔍 一致性检查
          </button>
          <button class="btn-gothic btn-small" @click="summarizeText">
            📝 生成总结
          </button>
        </div>
        
        <div v-if="aiResult" class="ai-result">
          <h4>AI输出：</h4>
          <div class="result-content">{{ aiResult }}</div>
          <button class="btn-gothic btn-small" @click="applyAIResult" style="margin-top: 10px;">
            ✅ 应用到编辑器
          </button>
        </div>
        
        <div v-if="aiLoading" class="ai-loading">
          <div class="loading-gothic"></div>
          <p>AI思考中...</p>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import axios from 'axios'

const toast = inject('toast')

const content = ref('')
const showAIPanel = ref(false)
const aiResult = ref('')
const aiLoading = ref(false)

const paragraphs = computed(() => {
  return content.value.split('\n').filter(p => p.trim()).length
})

async function generateChapter() {
  if (!content.value) {
    if (toast) toast('请先输入章节标题和大纲', 'warning')
    return
  }
  
  aiLoading.value = true
  try {
    const response = await axios.post('/api/ai/generate-chapter', {
      novel_id: 'temp',
      chapter_title: '测试章节',
      chapter_number: 1,
      outline: content.value
    })
    
    aiResult.value = response.data.content
    if (toast) toast('章节生成成功！', 'success')
  } catch (error) {
    console.error('生成失败:', error)
    if (toast) toast('生成失败，请检查API配置', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function suggestContinuation() {
  if (!content.value) {
    if (toast) toast('请先输入一些内容', 'warning')
    return
  }
  
  aiLoading.value = true
  try {
    const response = await axios.post('/api/ai/suggest-continuation', {
      text: content.value,
      style: 'continue'
    })
    
    aiResult.value = response.data.suggestion
    if (toast) toast('续写建议已生成', 'success')
  } catch (error) {
    if (toast) toast('生成失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function checkConsistency() {
  if (!content.value) {
    if (toast) toast('请先输入内容', 'warning')
    return
  }
  
  aiLoading.value = true
  try {
    const response = await axios.post('/api/ai/check-consistency', {
      chapter_content: content.value
    })
    
    aiResult.value = response.data.issues
    if (toast) toast('一致性检查完成', 'success')
  } catch (error) {
    if (toast) toast('检查失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

async function summarizeText() {
  if (!content.value) {
    if (toast) toast('请先输入内容', 'warning')
    return
  }
  
  aiLoading.value = true
  try {
    const response = await axios.post('/api/ai/summarize', {
      text: content.value,
      summary_type: 'plot'
    })
    
    aiResult.value = response.data.summary
    if (toast) toast('总结生成成功', 'success')
  } catch (error) {
    if (toast) toast('总结失败', 'error')
  } finally {
    aiLoading.value = false
  }
}

function applyAIResult() {
  content.value += '\n\n' + aiResult.value
  aiResult.value = ''
  if (toast) toast('已应用到编辑器', 'success')
}

function saveContent() {
  if (!content.value.trim()) {
    if (toast) toast('内容为空，无法保存', 'warning')
    return
  }
  
  // 保存到localStorage作为临时保存
  try {
    localStorage.setItem('editor_draft', content.value)
    localStorage.setItem('editor_draft_time', new Date().toISOString())
    if (toast) toast('已保存到本地', 'success')
  } catch (error) {
    console.error('保存失败:', error)
    if (toast) toast('保存失败', 'error')
  }
}
</script>

<style scoped>
.editor-page {
  animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.editor-layout {
  display: grid;
  grid-template-columns: 250px 1fr 350px;
  gap: 20px;
  margin-top: 20px;
  min-height: 700px;
}

.outline-panel {
  height: fit-content;
}

.outline-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 15px;
  font-size: 16px;
  letter-spacing: 1px;
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.chapter-item {
  padding: 10px;
  background: var(--bg-tertiary);
  border-left: 3px solid var(--border-gold);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.3s;
}

.chapter-item:hover {
  background: var(--bg-secondary);
  border-left-color: var(--gold-accent);
  transform: translateX(5px);
}

.editor-main {
  min-width: 0;
}

.editor-container {
  min-height: 700px;
  display: flex;
  flex-direction: column;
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

.editor-actions {
  display: flex;
  gap: 15px;
  margin-top: 15px;
  justify-content: flex-end;
}

.ai-panel {
  height: fit-content;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.ai-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 10px;
  font-size: 16px;
  letter-spacing: 1px;
}

.ai-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.btn-small {
  padding: 10px;
  font-size: 13px;
}

.ai-result {
  margin-top: 15px;
  padding: 15px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.ai-result h4 {
  color: var(--gold-accent);
  margin-bottom: 10px;
  font-size: 14px;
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

@media (max-width: 1200px) {
  .editor-layout {
    grid-template-columns: 1fr;
  }

  .outline-panel,
  .ai-panel {
    display: none;
  }
}
</style>
