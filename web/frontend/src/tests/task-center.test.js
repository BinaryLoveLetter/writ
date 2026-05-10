import { mount, flushPromises } from '@vue/test-utils'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import GenerationTaskCenter from '../components/GenerationTaskCenter.vue'

vi.mock('../utils/axios', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  }
}))

vi.mock('../utils/toast', () => ({
  showToast: vi.fn()
}))

import axios from '../utils/axios'

describe('GenerationTaskCenter', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  function mockInitialLoad() {
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: [
            {
              task_id: 'task-1',
              novel_id: 'novel-1',
              status: 'paused',
              is_done: false,
              can_control: true,
              persisted: true,
              recovered_from_db: true,
              progress_percent: 50,
              current_chapter: 3,
              total_chapters: 6,
              completed_chapters: 3,
              failed_chapters: 1,
              failed_chapter_numbers: [4],
              estimated_time_remaining: 120,
              seconds_since_update: 980,
              is_stale: true,
              has_checkpoint: true,
              checkpoint_completed_chapters: 3,
              checkpoint_total_chapters: 6,
              recovery_hint: '任务心跳超时，可优先使用最近断点恢复。',
              event_count: 2,
              warning_count: 1,
              error_count: 0,
              recent_events: [
                {
                  id: 'event-1',
                  event_type: 'chapter_failed',
                  severity: 'warning',
                  chapter_number: 4,
                  message: '第4章生成失败或超时。',
                  created_at: '2026-05-11T00:00:00Z'
                }
              ]
            }
          ]
        }
      })
      .mockResolvedValueOnce({
        data: {
          data: [
            {
              task_id: 'task-1',
              novel_id: 'novel-1',
              completed_chapters: 3,
              total_chapters: 6
            }
          ]
        }
      })
  }

  it('renders filtered task snapshots and failed chapters', async () => {
    mockInitialLoad()

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(axios.get).toHaveBeenNthCalledWith(1, '/generator/tasks')
    expect(axios.get).toHaveBeenNthCalledWith(2, '/generator/checkpoints')
    expect(wrapper.text()).toContain('任务 task-1')
    expect(wrapper.text()).toContain('已暂停')
    expect(wrapper.text()).toContain('50.0%')
    expect(wrapper.text()).toContain('#4')
    expect(wrapper.get('[data-testid="task-stale-badge"]').text()).toContain('心跳超时')
    expect(wrapper.get('[data-testid="task-persisted-badge"]').text()).toContain('已落库')
    expect(wrapper.get('[data-testid="task-recovered-badge"]').text()).toContain('重启恢复')
    expect(wrapper.get('[data-testid="task-recovery-hint"]').text()).toContain('断点恢复')
    expect(wrapper.get('[data-testid="task-diagnostics"]').text()).toContain('事件 2')
    expect(wrapper.get('[data-testid="task-diagnostics"]').text()).toContain('章节失败')
    expect(wrapper.text()).toContain('断点 3/6 章')
  })

  it('continues paused tasks and refreshes snapshots', async () => {
    mockInitialLoad()
    axios.post.mockResolvedValueOnce({ data: { success: true } })
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: [
            {
              task_id: 'task-1',
              novel_id: 'novel-1',
              status: 'running',
              is_done: false,
              progress_percent: 55,
              total_chapters: 6,
              completed_chapters: 3,
              failed_chapters: 0,
              failed_chapter_numbers: []
            }
          ]
        }
      })
      .mockResolvedValueOnce({ data: { data: [] } })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.findAll('button').find(button => button.text() === '继续').trigger('click')
    await flushPromises()

    expect(axios.post).toHaveBeenCalledWith('/generator/continue/task-1')
    expect(wrapper.emitted('task-changed')).toBeTruthy()
    expect(wrapper.text()).toContain('运行中')
  })

  it('resumes checkpoints for tasks with saved checkpoints', async () => {
    mockInitialLoad()
    axios.post.mockResolvedValueOnce({ data: { success: true } })
    axios.get
      .mockResolvedValueOnce({ data: { data: [] } })
      .mockResolvedValueOnce({ data: { data: [] } })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.findAll('button').find(button => button.text() === '恢复断点').trigger('click')
    await flushPromises()

    expect(axios.post).toHaveBeenCalledWith('/generator/resume/task-1')
  })
})
