import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { useGenerator } from '../composables/useGenerator'

vi.mock('../utils/axios', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn()
  }
}))

vi.mock('../utils/toast', () => ({
  showToast: vi.fn()
}))

import axios from '../utils/axios'

describe('useGenerator pipeline flow', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('polls one-click pipeline status and exposes follow-up actions', async () => {
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          pipeline_id: 'pipeline-1',
          novel_id: 'novel-1'
        }
      }
    })
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          pipeline_id: 'pipeline-1',
          status: 'completed_with_issues',
          novel_id: 'novel-1',
          steps: [],
          error: null,
          generation_progress: {
            task_id: 'task-1',
            progress_percent: 66.7,
            completed_chapters: 2,
            failed_chapters: 1,
            estimated_time_remaining: 120
          },
          next_actions: [
            {
              action: 'review_failed_chapters',
              description: '查看缺失或失败章节，修复后再运行发布检查。'
            }
          ]
        }
      }
    })

    const generator = useGenerator({ value: 'novel-1' })

    await generator.oneClickGenerate({ title: '测试小说' })
    await vi.advanceTimersByTimeAsync(3000)

    expect(axios.post).toHaveBeenCalledWith('/generator/one-click', { title: '测试小说' })
    expect(axios.get).toHaveBeenCalledWith('/generator/pipeline/pipeline-1')
    expect(generator.pipelineId.value).toBe('pipeline-1')
    expect(generator.pipelineStatus.value.status).toBe('completed_with_issues')
    expect(generator.pipelineNextActions.value[0].action).toBe('review_failed_chapters')
    expect(generator.completedChapters.value).toBe(2)
    expect(generator.failedChapters.value).toBe(1)
    expect(generator.isGenerating.value).toBe(false)
    expect(generator.logs.value.some(log => log.message.includes('存在失败章节'))).toBe(true)
  })
})
