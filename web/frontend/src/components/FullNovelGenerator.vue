<template>
  <div v-if="visible" class="modal-overlay" @click.self="close">
    <div class="modal-content gothic-card">
      <div class="modal-header">
        <h2 class="cinnabar-text">🚀 一键生成小说</h2>
        <button class="close-btn" @click="close">×</button>
      </div>

      <div v-if="!isGenerating" class="config-section">
        <div class="form-group">
          <label>📖 小说规模</label>
          <div class="scale-grid">
            <button
              v-for="preset in scalePresets"
              :key="preset.value"
              class="scale-card"
              :class="{ active: selectedScale === preset.value }"
              @click="applyPreset(preset.value)"
            >
              <span class="scale-icon">{{ preset.icon }}</span>
              <span class="scale-name">{{ preset.label }}</span>
              <span class="scale-detail">{{ preset.detail }}</span>
            </button>
          </div>
          <div class="param-explain">
            <p>💡 <b>规模选择建议：</b>首次使用建议从「20万短故事」开始体验效果。规模越大，生成时间越长，对API稳定性要求越高。100万字以上建议分多次生成。</p>
          </div>
        </div>

        <div class="form-group">
          <label>总章节数</label>
          <input
            type="number"
            v-model.number="config.total_chapters"
            min="1"
            max="1000"
            placeholder="例如：67"
            class="input-gothic"
          />
          <small>当前预估总字数：{{ estimatedWords }}万字</small>
        </div>

        <div class="form-group">
          <label>每章字数</label>
          <input
            type="number"
            v-model.number="config.chapter_length"
            min="1000"
            max="10000"
            step="500"
            placeholder="例如：3000"
            class="input-gothic"
          />
          <small>一般网文每章2000-4000字</small>
          <div class="param-explain">
            <p>💡 <b>字数说明：</b>这是AI生成时的目标字数，实际生成字数会有±20%的浮动。2000字适合快节奏爽文，3000字是主流网文章节长度，4000字以上适合细节丰富的正剧。</p>
          </div>
        </div>

        <div class="form-group">
          <label>🎨 创意度 (0-1)　当前：{{ config.creativity }}</label>
          <input
            type="range"
            v-model.number="config.creativity"
            min="0"
            max="1"
            step="0.1"
          />
          <div class="creativity-scale">
            <span class="cs-low" :class="{ active: config.creativity <= 0.3 }">保守 0-0.3</span>
            <span class="cs-mid" :class="{ active: config.creativity > 0.3 && config.creativity <= 0.6 }">平衡 0.4-0.6</span>
            <span class="cs-rec" :class="{ active: config.creativity > 0.6 && config.creativity <= 0.8 }">推荐 0.7-0.8</span>
            <span class="cs-high" :class="{ active: config.creativity > 0.8 }">奔放 0.9-1.0</span>
          </div>
          <div class="param-explain">
            <p>💡 <b>创意度 = AI的"想象力开关"</b></p>
            <ul>
              <li><b>0~0.3 保守：</b>AI严格按大纲写，文字稳定但可能平淡，适合需要精确控制的场景</li>
              <li><b>0.4~0.6 平衡：</b>适度发挥，基本遵循大纲，偶尔有小惊喜</li>
              <li><b>0.7~0.8 推荐：</b>最佳平衡点！既有创意又不失控，适合大多数网文 ← <b>新手首选</b></li>
              <li><b>0.9~1.0 奔放：</b>AI大幅发挥，可能出现意想不到的情节转折，但也可能偏离大纲、前后矛盾</li>
            </ul>
            <p>⚠️ 创意度越高，生成结果越不可预测。如果发现情节跑偏，请降低创意度重新生成。</p>
          </div>
        </div>

        <div v-if="selectedScale && selectedScale !== 'custom'" class="form-group">
          <label>📚 卷/篇结构（{{ volumeCount }}卷）</label>
          <div class="volume-list">
            <div v-for="vol in volumeList" :key="vol.volume_number" class="volume-item">
              <span class="vol-num">第{{ vol.volume_number }}卷</span>
              <input
                type="text"
                v-model="vol.title"
                :placeholder="`卷${vol.volume_number}标题`"
                class="vol-title-input"
              />
              <span class="vol-chapters">第{{ vol.start_chapter }}-{{ vol.end_chapter }}章</span>
            </div>
          </div>
          <div class="param-explain">
            <p>💡 <b>卷结构：</b>每卷相当于一个大的故事弧。你可以修改每卷标题来引导AI的写作方向，例如"初入江湖"、"名震天下"、"巅峰对决"等。</p>
          </div>
        </div>

        <div class="form-group">
          <label>生成模式</label>
          <div class="mode-options">
            <label class="mode-option" :class="{ active: config.sequential_generation }">
              <input type="radio" v-model="config.sequential_generation" :value="true" />
              <span>🔗 顺序生成</span>
              <small>逐章生成，情节连贯性最佳（推荐长篇）</small>
            </label>
            <label class="mode-option" :class="{ active: !config.sequential_generation }">
              <input type="radio" v-model="config.sequential_generation" :value="false" />
              <span>⚡ 并发生成</span>
              <small>多章同时生成，速度快但连贯性稍弱</small>
            </label>
          </div>
          <div class="param-explain">
            <p>💡 <b>模式区别：</b>顺序生成是写完第1章再写第2章，AI知道前文内容，情节自然连贯；并发生成是同时写多章，速度快但各章之间可能缺乏呼应。20万字以下两种差别不大，50万字以上强烈推荐顺序生成。</p>
          </div>
        </div>

        <div class="form-group" v-if="!config.sequential_generation">
          <label>并发数</label>
          <input
            type="number"
            v-model.number="config.max_concurrent"
            min="1"
            max="10"
            placeholder="例如：3"
            class="input-gothic"
          />
          <small>同时生成的章节数，越高越快但可能触发API限流</small>
          <div class="param-explain">
            <p>💡 <b>并发数：</b>即同时让AI写几章。建议设为2-3，太高容易触发API频率限制导致生成失败。</p>
          </div>
        </div>

        <div class="form-group">
          <label>📎 上下文窗口　当前：{{ config.context_window }}章</label>
          <input
            type="range"
            v-model.number="config.context_window"
            min="1"
            max="20"
            step="1"
          />
          <div class="param-explain">
            <p>💡 <b>上下文窗口 = AI的"记忆长度"</b></p>
            <ul>
              <li><b>1-3章：</b>AI只记得最近几章，适合快节奏爽文，但可能出现前后不一致</li>
              <li><b>5-8章：</b>AI能记住较多前文，人物和情节更连贯 ← <b>推荐</b></li>
              <li><b>10-20章：</b>AI记忆最深，连贯性最好，但消耗更多Token（费用更高）</li>
            </ul>
            <p>⚠️ 窗口越大，每次生成消耗的Token越多，成本越高。短篇建议3章，长篇建议5-8章即可。</p>
          </div>
        </div>

        <div class="form-group checkbox-group">
          <label>
            <input type="checkbox" v-model="config.enable_quality_check" />
            启用质量检查（推荐）
          </label>
          <div class="param-explain inline">
            <p>每章生成后自动检查人物一致性、情节逻辑等，发现问题会自动重试</p>
          </div>
          <label>
            <input type="checkbox" v-model="config.auto_retry" />
            自动重试失败章节
          </label>
          <div class="param-explain inline">
            <p>生成失败时自动重试最多2次，避免因偶发错误导致整本书中断</p>
          </div>
          <label>
            <input type="checkbox" v-model="config.enable_volume_summary" />
            启用卷级摘要（长篇推荐）
          </label>
          <div class="param-explain inline">
            <p>每卷结束后自动生成摘要，下一卷生成时参考，保持跨卷情节连贯。50万字以上强烈建议开启</p>
          </div>
        </div>

        <div class="estimated-info">
          <p>📊 规模：{{ currentScaleLabel }}</p>
          <p>📝 预估总字数：{{ estimatedWords }}万字</p>
          <p>📚 卷数：{{ volumeCount }}卷</p>
          <p>⏱️ 预计耗时：{{ estimatedTime }}</p>
          <p>💰 预估成本：¥{{ estimatedCost }}</p>
          <p>🔄 生成模式：{{ config.sequential_generation ? '顺序（推荐）' : '并发' }}</p>
        </div>

        <div class="warning-box">
          <p>⚠️ 重要提示：</p>
          <ul>
            <li><b>首次使用请从「20万短故事」开始</b>，确认效果满意后再尝试更大规模</li>
            <li>百万字长篇生成可能需要数小时，请保持页面打开</li>
            <li>支持断点续传，意外中断后可继续</li>
            <li>AI生成的内容可能需要人工润色修改，不建议直接发布</li>
            <li>创意度越高，结果越不可预测——如果效果不理想，请降低创意度重试</li>
            <li>生成前请确保已在「机关术」中配置好可用的API密钥</li>
          </ul>
        </div>
      </div>

      <div v-else class="progress-section">
        <div class="progress-header">
          <h3 class="cinnabar-text">生成进度 - {{ currentScaleLabel }}</h3>
          <button class="btn-cancel" @click="cancelTask" :disabled="cancelling">
            {{ cancelling ? '取消中...' : '❌ 取消' }}
          </button>
        </div>

        <div class="progress-bar-container">
          <div class="progress-bar" :style="{ width: progressPercent + '%' }"></div>
          <span class="progress-text">{{ progressPercent.toFixed(1) }}%</span>
        </div>

        <div class="progress-details">
          <p>✅ 已完成：{{ completedChapters }} / {{ config.total_chapters }} 章</p>
          <p>📝 已生成：{{ (completedChapters * config.chapter_length / 10000).toFixed(1) }} 万字</p>
          <p v-if="failedChapters > 0" class="error-text">
            ❌ 失败：{{ failedChapters }} 章
          </p>
          <p v-if="estimatedTimeRemaining">
            ⏱️ 预计剩余：{{ formatTime(estimatedTimeRemaining) }}
          </p>
        </div>

        <div class="progress-log">
          <h4>生成日志</h4>
          <div class="log-content" ref="logContainer">
            <p v-for="(log, index) in logs" :key="index" :class="log.type">
              {{ log.message }}
            </p>
          </div>
        </div>
      </div>

      <div class="modal-footer">
        <button class="btn-gothic" @click="close" v-if="!isGenerating">取消</button>
        <button
          class="btn-gothic btn-primary"
          @click="startGeneration"
          :disabled="isGenerating || !isValid"
          v-if="!isGenerating"
        >
          🚀 开始生成
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import axios from '../utils/axios'
import { showToast } from '../utils/toast'

const props = defineProps({
  novelId: {
    type: String,
    required: true
  },
  visible: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['close', 'success'])

const scalePresets = [
  { value: 'short_story', label: '20万短故事', detail: '67章·3卷', icon: '📖' },
  { value: 'novella', label: '50万中篇', detail: '125章·5卷', icon: '📚' },
  { value: 'novel', label: '80万长篇', detail: '200章·6卷', icon: '🗡' },
  { value: 'long_novel', label: '100万超长篇', detail: '250章·8卷', icon: '⚔' },
  { value: 'epic', label: '200万史诗', detail: '500章·10卷', icon: '👑' },
  { value: 'custom', label: '自定义', detail: '自由配置', icon: '⚙' },
]

const presetConfigs = {
  short_story: { total_chapters: 67, chapter_length: 3000, volumes: 3, chapters_per_volume: 22 },
  novella: { total_chapters: 125, chapter_length: 4000, volumes: 5, chapters_per_volume: 25 },
  novel: { total_chapters: 200, chapter_length: 4000, volumes: 6, chapters_per_volume: 33 },
  long_novel: { total_chapters: 250, chapter_length: 4000, volumes: 8, chapters_per_volume: 31 },
  epic: { total_chapters: 500, chapter_length: 4000, volumes: 10, chapters_per_volume: 50 },
}

const selectedScale = ref('short_story')
const volumeList = ref([])

const config = ref({
  total_chapters: 67,
  chapter_length: 3000,
  creativity: 0.7,
  max_concurrent: 3,
  enable_quality_check: true,
  auto_retry: true,
  max_retries: 2,
  api_rate_limit: 10,
  sequential_generation: true,
  context_window: 5,
  enable_volume_summary: true
})

const isGenerating = ref(false)
const taskId = ref(null)
const cancelling = ref(false)
const progressPercent = ref(0)
const completedChapters = ref(0)
const failedChapters = ref(0)
const estimatedTimeRemaining = ref(null)
const logs = ref([])
const logContainer = ref(null)

function applyPreset(scale) {
  selectedScale.value = scale
  if (scale === 'custom') {
    volumeList.value = []
    return
  }
  
  const preset = presetConfigs[scale]
  if (!preset) return
  
  config.value.total_chapters = preset.total_chapters
  config.value.chapter_length = preset.chapter_length
  config.value.sequential_generation = true
  config.value.context_window = scale === 'short_story' ? 3 : 5
  config.value.enable_volume_summary = true
  
  buildVolumeList(preset.volumes, preset.chapters_per_volume, preset.total_chapters)
}

function buildVolumeList(volumeCount, chaptersPerVolume, totalChapters) {
  volumeList.value = []
  let chapterOffset = 1
  
  for (let i = 1; i <= volumeCount; i++) {
    const isLast = i === volumeCount
    const chaptersInVolume = isLast 
        ? (totalChapters - chapterOffset + 1)
        : Math.min(chaptersPerVolume, totalChapters - chapterOffset + 1)
    
    volumeList.value.push({
      volume_number: i,
      title: `第${i}卷`,
      outline: '',
      start_chapter: chapterOffset,
      end_chapter: chapterOffset + chaptersInVolume - 1
    })
    
    chapterOffset += chaptersInVolume
    if (chapterOffset > totalChapters) break
  }
}

const volumeCount = computed(() => {
  if (selectedScale.value === 'custom') return 0
  return volumeList.value.length
})

const estimatedWords = computed(() => {
  return ((config.value.total_chapters * config.value.chapter_length) / 10000).toFixed(0)
})

const currentScaleLabel = computed(() => {
  const found = scalePresets.find(p => p.value === selectedScale.value)
  return found ? found.label : '自定义'
})

const isValid = computed(() => {
  return config.value.total_chapters >= 1 && 
         config.value.total_chapters <= 1000 &&
         config.value.chapter_length >= 1000 &&
         config.value.chapter_length <= 10000
})

const estimatedTime = computed(() => {
  const minutesPerChapter = config.value.sequential_generation ? 3 : 1.5
  const minutes = config.value.total_chapters * minutesPerChapter
  if (minutes < 60) {
    return `${Math.round(minutes)}分钟`
  } else {
    const hours = Math.floor(minutes / 60)
    const mins = Math.round(minutes % 60)
    return `${hours}小时${mins > 0 ? mins + '分钟' : ''}`
  }
})

const estimatedCost = computed(() => {
  const totalTokens = config.value.total_chapters * config.value.chapter_length * 1.5
  const cost = (totalTokens / 1000) * 0.005
  return cost.toFixed(2)
})

async function startGeneration() {
  try {
    isGenerating.value = true
    addLog('正在启动生成任务...', 'info')
    
    const payload = {
      novel_id: props.novelId,
      total_chapters: config.value.total_chapters,
      chapter_length: config.value.chapter_length,
      creativity: config.value.creativity,
      max_concurrent: config.value.max_concurrent,
      enable_quality_check: config.value.enable_quality_check,
      auto_retry: config.value.auto_retry,
      max_retries: config.value.max_retries,
      api_rate_limit: config.value.api_rate_limit,
      sequential_generation: config.value.sequential_generation,
      context_window: config.value.context_window,
      enable_volume_summary: config.value.enable_volume_summary,
    }
    
    if (selectedScale.value !== 'custom') {
      payload.scale = selectedScale.value
    }
    
    if (volumeList.value.length > 0) {
      payload.volumes = volumeList.value
    }
    
    const response = await axios.post('/generator/start', payload)
    
    taskId.value = response.data.task_id
    addLog(`✅ 任务已启动: ${taskId.value}`, 'success')
    addLog(response.data.message, 'info')
    addLog(`生成模式: ${response.data.generation_mode}`, 'info')
    
    connectWebSocket()
    
  } catch (error) {
    console.error('启动生成失败:', error)
    showToast('启动失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
    isGenerating.value = false
  }
}

let pollInterval = null
function pollProgress() {
  pollInterval = setInterval(async () => {
    try {
      const response = await axios.get(`/generator/status/${taskId.value}`)
      const status = response.data
      
      progressPercent.value = status.progress_percent
      completedChapters.value = status.completed_chapters
      failedChapters.value = status.failed_chapters
      estimatedTimeRemaining.value = status.estimated_time_remaining
      
      if (status.current_chapter > 0) {
        addLog(`正在生成第 ${status.current_chapter} 章...`, 'info')
      }
      
      if (status.status === 'completed') {
        clearInterval(pollInterval)
        addLog('🎉 生成完成！', 'success')
        showToast('小说生成完成！', 'success')
        
        setTimeout(() => {
          close()
          emit('success')
        }, 2000)
      } else if (status.status === 'failed') {
        clearInterval(pollInterval)
        addLog('❌ 生成失败: ' + status.error_message, 'error')
        showToast('生成失败', 'error')
        isGenerating.value = false
      } else if (status.status === 'cancelled') {
        clearInterval(pollInterval)
        addLog('⚠️ 任务已取消', 'warning')
        isGenerating.value = false
      }
      
    } catch (error) {
      console.error('获取进度失败:', error)
    }
  }, 2000)
}

async function cancelTask() {
  if (!confirm('确定要取消生成任务吗？')) return
  
  cancelling.value = true
  
  try {
    await axios.post(`/generator/cancel/${taskId.value}`)
    addLog('正在取消任务...', 'warning')
  } catch (error) {
    console.error('取消失败:', error)
    showToast('取消失败', 'error')
  } finally {
    cancelling.value = false
  }
}

let ws = null
function connectWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const wsUrl = `${protocol}//${window.location.host}/api/ws/generator/${taskId.value}`
  
  ws = new WebSocket(wsUrl)
  
  ws.onopen = () => {
    addLog('🔌 WebSocket连接已建立', 'success')
  }
  
  ws.onmessage = (event) => {
    try {
      const message = JSON.parse(event.data)
      
      if (message.type === 'progress_update') {
        const data = message.data
        progressPercent.value = data.progress_percent
        completedChapters.value = data.completed_chapters
        failedChapters.value = data.failed_chapters
        estimatedTimeRemaining.value = data.estimated_time_remaining
        
        if (data.current_chapter > 0) {
          addLog(`正在生成第 ${data.current_chapter} 章...`, 'info')
        }
        
        if (data.status === 'completed') {
          addLog('🎉 生成完成！', 'success')
          showToast('小说生成完成！', 'success')
          
          setTimeout(() => {
            close()
            emit('success')
          }, 2000)
        } else if (data.status === 'failed') {
          addLog('❌ 生成失败', 'error')
          showToast('生成失败', 'error')
          isGenerating.value = false
        } else if (data.status === 'cancelled') {
          addLog('⚠️ 任务已取消', 'warning')
          isGenerating.value = false
        }
      }
    } catch (error) {
      console.error('WebSocket消息解析失败:', error)
    }
  }
  
  ws.onerror = (error) => {
    console.error('WebSocket错误:', error)
    addLog('⚠️ WebSocket连接错误，切换到轮询模式', 'warning')
    pollProgress()
  }
  
  ws.onclose = () => {
    addLog('🔌 WebSocket连接已关闭', 'info')
  }
}

function addLog(message, type = 'info') {
  logs.value.push({
    message: `[${new Date().toLocaleTimeString()}] ${message}`,
    type
  })
  
  nextTick(() => {
    if (logContainer.value) {
      logContainer.value.scrollTop = logContainer.value.scrollHeight
    }
  })
}

function formatTime(seconds) {
  if (!seconds) return '--'
  if (seconds < 60) {
    return `${seconds}秒`
  } else if (seconds < 3600) {
    return `${Math.floor(seconds / 60)}分钟`
  } else {
    const hours = Math.floor(seconds / 3600)
    const mins = Math.floor((seconds % 3600) / 60)
    return `${hours}小时${mins}分钟`
  }
}

function close() {
  if (pollInterval) {
    clearInterval(pollInterval)
  }
  if (ws) {
    ws.close()
    ws = null
  }
  emit('close')
}

watch(() => props.visible, (newVal) => {
  if (newVal) {
    applyPreset('short_story')
  }
  if (!newVal) {
    if (pollInterval) {
      clearInterval(pollInterval)
    }
    isGenerating.value = false
    logs.value = []
  }
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(6px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 9999;
}

.modal-content {
  width: 92%;
  max-width: 800px;
  max-height: 90vh;
  overflow-y: auto;
  padding: 28px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-gold);
}

.modal-header h2 {
  margin: 0;
  font-size: 20px;
  letter-spacing: 2px;
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 32px;
  cursor: pointer;
  line-height: 1;
  transition: color 0.2s;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 1px;
}

.form-group input[type="number"] {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
}

.form-group input[type="number"]:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.form-group input[type="range"] {
  width: 100%;
  accent-color: var(--cinnabar);
}

.form-group small {
  display: block;
  color: var(--ink-light);
  margin-top: 4px;
  font-size: 12px;
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain.inline {
  margin-top: 4px;
  margin-left: 24px;
  padding: 6px 10px;
  background: rgba(212, 168, 67, 0.03);
  border-left-width: 2px;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain.inline p {
  font-size: 12px;
  margin: 3px 0;
  color: var(--ink-light);
}

.param-explain ul {
  margin: 6px 0;
  padding-left: 18px;
}

.param-explain li {
  margin: 5px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.6;
}

.param-explain b {
  color: var(--gold-light);
}

.creativity-scale {
  display: flex;
  gap: 0;
  margin-top: 8px;
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
}

.creativity-scale span {
  flex: 1;
  text-align: center;
  padding: 6px 4px;
  font-size: 11px;
  color: var(--ink-light);
  background: var(--bg-dark);
  transition: all 0.3s;
  letter-spacing: 0.5px;
}

.creativity-scale span.active {
  font-weight: 700;
  color: white;
}

.cs-low.active {
  background: rgba(58, 122, 82, 0.4);
  color: var(--jade-light);
}

.cs-mid.active {
  background: rgba(212, 168, 67, 0.3);
  color: var(--gold-light);
}

.cs-rec.active {
  background: rgba(194, 58, 43, 0.35);
  color: var(--cinnabar-light);
}

.cs-high.active {
  background: rgba(194, 58, 43, 0.6);
  color: #ff8888;
}

.range-value {
  display: inline-block;
  margin-left: 12px;
  color: var(--gold-accent);
  font-weight: bold;
  font-size: 14px;
}

.scale-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.scale-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 14px 8px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
  color: var(--paper-white);
}

.scale-card:hover {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.06);
  transform: translateY(-2px);
}

.scale-card.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.12);
  box-shadow: 0 0 12px rgba(194, 58, 43, 0.2);
}

.scale-icon {
  font-size: 28px;
  margin-bottom: 6px;
}

.scale-name {
  color: var(--paper-white);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 1px;
}

.scale-detail {
  color: var(--ink-light);
  font-size: 11px;
  margin-top: 3px;
}

.volume-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
  padding: 10px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
}

.volume-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
}

.vol-num {
  color: var(--cinnabar);
  font-weight: 600;
  font-size: 13px;
  white-space: nowrap;
}

.vol-title-input {
  flex: 1;
  padding: 6px 10px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 3px;
  color: var(--paper-white);
  font-size: 13px;
  font-family: var(--font-primary);
}

.vol-title-input:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.vol-chapters {
  color: var(--ink-light);
  font-size: 12px;
  white-space: nowrap;
}

.mode-options {
  display: flex;
  gap: 12px;
}

.mode-option {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 14px;
  background: var(--bg-dark);
  border: 2px solid var(--border-gold);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.mode-option:hover {
  border-color: var(--gold-accent);
}

.mode-option.active {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.08);
}

.mode-option input[type="radio"] {
  margin-bottom: 4px;
  accent-color: var(--cinnabar);
}

.mode-option span {
  color: var(--paper-white);
  font-weight: 600;
  font-size: 14px;
}

.mode-option small {
  margin-top: 4px;
  color: var(--ink-light);
}

.checkbox-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.checkbox-group label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-weight: 400;
  font-size: 13px;
}

.checkbox-group input[type="checkbox"] {
  accent-color: var(--cinnabar);
}

.estimated-info {
  background: var(--bg-dark);
  padding: 18px;
  border-radius: 6px;
  margin: 20px 0;
  border-left: 3px solid var(--gold-accent);
}

.estimated-info p {
  margin: 8px 0;
  color: var(--paper-white);
  font-size: 14px;
  line-height: 1.6;
}

.warning-box {
  background: rgba(255, 193, 7, 0.08);
  border: 1px solid rgba(255, 193, 7, 0.3);
  border-radius: 6px;
  padding: 16px;
  margin: 20px 0;
}

.warning-box p {
  color: #ffc107;
  margin: 0 0 8px 0;
  font-weight: bold;
  font-size: 14px;
}

.warning-box ul {
  margin: 0;
  padding-left: 20px;
  color: var(--ink-light);
}

.warning-box li {
  margin: 6px 0;
  font-size: 13px;
  line-height: 1.5;
}

.progress-section {
  margin-top: 20px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.progress-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 1px;
}

.btn-cancel {
  padding: 8px 16px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
}

.btn-cancel:hover:not(:disabled) {
  background: var(--cinnabar);
  color: white;
  border-color: var(--cinnabar);
}

.btn-cancel:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.progress-bar-container {
  position: relative;
  height: 32px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 16px;
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar-dark), var(--cinnabar), var(--cinnabar-light));
  transition: width 0.3s ease;
}

.progress-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: white;
  font-weight: bold;
  font-size: 14px;
  text-shadow: 1px 1px 3px rgba(0, 0, 0, 0.8);
}

.progress-details {
  margin-bottom: 20px;
}

.progress-details p {
  margin: 8px 0;
  color: var(--paper-white);
  font-size: 14px;
}

.error-text {
  color: #ff4444;
}

.progress-log {
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  padding: 16px;
  max-height: 300px;
  overflow-y: auto;
}

.progress-log h4 {
  color: var(--gold-accent);
  margin: 0 0 12px 0;
  font-size: 14px;
  letter-spacing: 1px;
}

.log-content {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.6;
}

.log-content p {
  margin: 4px 0;
  padding: 2px 0;
}

.log-content .info {
  color: var(--ink-light);
}

.log-content .success {
  color: #4caf50;
}

.log-content .error {
  color: #ff4444;
}

.log-content .warning {
  color: #ffc107;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid var(--border-ink);
}

.btn-gothic {
  padding: 10px 24px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  cursor: pointer;
  transition: all 0.3s;
  font-family: var(--font-primary);
  font-size: 14px;
  letter-spacing: 1px;
}

.btn-gothic:hover:not(:disabled) {
  border-color: var(--gold-accent);
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 10px rgba(212, 168, 67, 0.15);
}

.btn-gothic:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: linear-gradient(135deg, var(--cinnabar-dark), var(--cinnabar));
  border-color: var(--cinnabar);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: var(--cinnabar);
  box-shadow: 0 4px 16px rgba(194, 58, 43, 0.3);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

@media (max-width: 768px) {
  .scale-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .mode-options {
    flex-direction: column;
  }
}
</style>
