import { ref, computed } from 'vue'
import axios from '../utils/axios'
import { showToast } from '../utils/toast'

const SCALE_PRESETS = [
  { value: 'short_story', label: '20万短故事', detail: '67章·3卷', icon: '📖' },
  { value: 'novella', label: '50万中篇', detail: '125章·5卷', icon: '📚' },
  { value: 'novel', label: '80万长篇', detail: '200章·6卷', icon: '🗡' },
  { value: 'long_novel', label: '100万超长篇', detail: '250章·8卷', icon: '⚔' },
  { value: 'epic', label: '200万史诗', detail: '500章·10卷', icon: '👑' },
  { value: 'custom', label: '自定义', detail: '自由配置', icon: '⚙' },
]

const PRESET_CONFIGS = {
  short_story: { total_chapters: 67, chapter_length: 3000, volumes: 3, chapters_per_volume: 22 },
  novella: { total_chapters: 125, chapter_length: 4000, volumes: 5, chapters_per_volume: 25 },
  novel: { total_chapters: 200, chapter_length: 4000, volumes: 6, chapters_per_volume: 33 },
  long_novel: { total_chapters: 250, chapter_length: 4000, volumes: 8, chapters_per_volume: 31 },
  epic: { total_chapters: 500, chapter_length: 4000, volumes: 10, chapters_per_volume: 50 },
}

export function useGenerator(novelId) {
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

  let pollInterval = null
  let ws = null

  const estimatedWords = computed(() =>
    ((config.value.total_chapters * config.value.chapter_length) / 10000).toFixed(0)
  )

  const currentScaleLabel = computed(() => {
    const found = SCALE_PRESETS.find(p => p.value === selectedScale.value)
    return found ? found.label : '自定义'
  })

  const isValid = computed(() =>
    config.value.total_chapters >= 1 &&
    config.value.total_chapters <= 1000 &&
    config.value.chapter_length >= 1000 &&
    config.value.chapter_length <= 10000
  )

  const estimatedTime = computed(() => {
    const minutesPerChapter = config.value.sequential_generation ? 3 : 1.5
    const minutes = config.value.total_chapters * minutesPerChapter
    if (minutes < 60) return `${Math.round(minutes)}分钟`
    const hours = Math.floor(minutes / 60)
    const mins = Math.round(minutes % 60)
    return `${hours}小时${mins > 0 ? mins + '分钟' : ''}`
  })

  const estimatedCost = computed(() => {
    const totalTokens = config.value.total_chapters * config.value.chapter_length * 1.5
    return ((totalTokens / 1000) * 0.005).toFixed(2)
  })

  const volumeCount = computed(() => {
    if (selectedScale.value === 'custom') return 0
    return volumeList.value.length
  })

  function applyPreset(scale) {
    selectedScale.value = scale
    if (scale === 'custom') {
      volumeList.value = []
      return
    }
    const preset = PRESET_CONFIGS[scale]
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

  function addLog(message, type = 'info') {
    logs.value.push({
      message: `[${new Date().toLocaleTimeString()}] ${message}`,
      type
    })
  }

  async function startGeneration() {
    try {
      isGenerating.value = true
      addLog('正在启动生成任务...', 'info')

      const payload = {
        novel_id: novelId.value,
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

      if (selectedScale.value !== 'custom') payload.scale = selectedScale.value
      if (volumeList.value.length > 0) payload.volumes = volumeList.value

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

  function pollProgress() {
    pollInterval = setInterval(async () => {
      try {
        const response = await axios.get(`/generator/status/${taskId.value}`)
        const status = response.data
        progressPercent.value = status.progress_percent
        completedChapters.value = status.completed_chapters
        failedChapters.value = status.failed_chapters
        estimatedTimeRemaining.value = status.estimated_time_remaining
        if (status.current_chapter > 0) addLog(`正在生成第 ${status.current_chapter} 章...`, 'info')
        if (status.status === 'completed') {
          clearInterval(pollInterval)
          addLog('🎉 生成完成！', 'success')
          showToast('小说生成完成！', 'success')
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

  function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/api/ws/generator/${taskId.value}`
    ws = new WebSocket(wsUrl)
    ws.onopen = () => addLog('🔌 WebSocket连接已建立', 'success')
    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        if (message.type === 'progress_update') {
          const data = message.data
          progressPercent.value = data.progress_percent
          completedChapters.value = data.completed_chapters
          failedChapters.value = data.failed_chapters
          estimatedTimeRemaining.value = data.estimated_time_remaining
          if (data.current_chapter > 0) addLog(`正在生成第 ${data.current_chapter} 章...`, 'info')
          if (data.status === 'completed') {
            addLog('🎉 生成完成！', 'success')
            showToast('小说生成完成！', 'success')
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
    ws.onerror = () => {
      addLog('⚠️ WebSocket连接错误，切换到轮询模式', 'warning')
      pollProgress()
    }
    ws.onclose = () => addLog('🔌 WebSocket连接已关闭', 'info')
  }

  function formatTime(seconds) {
    if (!seconds) return '--'
    if (seconds < 60) return `${seconds}秒`
    if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`
    const hours = Math.floor(seconds / 3600)
    const mins = Math.floor((seconds % 3600) / 60)
    return `${hours}小时${mins}分钟`
  }

  function cleanup() {
    if (pollInterval) { clearInterval(pollInterval); pollInterval = null }
    if (ws) { ws.close(); ws = null }
  }

  const checkpoints = ref([])
  const pipelineId = ref(null)

  async function fetchCheckpoints() {
    try {
      const res = await axios.get('/generator/checkpoints')
      checkpoints.value = res.data.data || []
    } catch (error) {
      console.error('获取断点失败:', error)
    }
  }

  async function resumeFromCheckpoint(taskId) {
    try {
      addLog('正在从断点恢复...', 'info')
      const res = await axios.post(`/generator/resume/${taskId}`)
      taskId.value = res.data.new_task_id
      isGenerating.value = true
      addLog(`✅ 已从第 ${res.data.resumed_from_chapter} 章恢复`, 'success')
      connectWebSocket()
    } catch (error) {
      showToast('断点续传失败', 'error')
    }
  }

  async function oneClickGenerate(params) {
    try {
      isGenerating.value = true
      addLog('正在启动一键全流程生成...', 'info')
      const res = await axios.post('/generator/one-click', params)
      pipelineId.value = res.data.pipeline_id
      addLog(`✅ 全流程已启动: ${res.data.pipeline_id}`, 'success')
      addLog(`小说ID: ${res.data.novel_id}`, 'info')
      return res.data
    } catch (error) {
      showToast('一键生成失败: ' + (error.response?.data?.detail || '未知错误'), 'error')
      isGenerating.value = false
    }
  }

  function reset() {
    cleanup()
    isGenerating.value = false
    logs.value = []
  }

  return {
    scalePresets: SCALE_PRESETS,
    selectedScale,
    volumeList,
    config,
    isGenerating,
    cancelling,
    progressPercent,
    completedChapters,
    failedChapters,
    estimatedTimeRemaining,
    logs,
    volumeCount,
    estimatedWords,
    currentScaleLabel,
    isValid,
    estimatedTime,
    estimatedCost,
    applyPreset,
    startGeneration,
    cancelTask,
    formatTime,
    addLog,
    cleanup,
    reset,
    checkpoints,
    pipelineId,
    fetchCheckpoints,
    resumeFromCheckpoint,
    oneClickGenerate
  }
}
