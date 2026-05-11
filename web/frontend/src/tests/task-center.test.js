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
          data: {
            items: [
              {
                task_id: 'task-1',
                task_type: 'generation',
                novel_id: 'novel-1',
                status: 'paused',
                is_terminal: false,
                persisted: true,
                recovered_from_db: true,
                progress_percent: 50,
                summary: {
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
                  event_count: 2,
                  warning_count: 1,
                  error_count: 0,
                },
                controls: {
                  can_cancel: true,
                  can_pause: false,
                  can_resume: true,
                  can_retry: true,
                },
                routes: {
                  resume: '/api/generator/continue/task-1',
                  retry: '/api/generator/resume/task-1',
                  cancel: '/api/generator/cancel/task-1',
                },
                recovery_hint: '任务心跳超时，可优先使用最近断点恢复。',
              },
              {
                task_id: 'rev-batch-1',
                task_type: 'low_score_revision_batch',
                novel_id: 'novel-1',
                status: 'completed_with_issues',
                is_terminal: true,
                progress_percent: 50,
                summary: {
                  total_items: 2,
                  completed_count: 1,
                  failed_count: 1,
                  pending_count: 0,
                  skipped_count: 0,
                  llm_calls_performed: 2,
                  max_llm_calls: 4,
                },
                controls: {
                  can_cancel: false,
                  can_resume: false,
                  can_retry: true,
                },
                routes: {
                  retry: '/api/chapters/revision-batches/rev-batch-1/retry-failed',
                },
              },
            ]
          }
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
      .mockResolvedValueOnce({
        data: {
          data: {
            events: [
              {
                id: 'generation:event-1',
                task_id: 'task-1',
                task_type: 'generation',
                novel_id: 'novel-1',
                event_type: 'chapter_failed',
                severity: 'error',
                chapter_number: 4,
                message: '章节失败，等待断点恢复',
                created_at: '2026-05-11T00:12:00Z',
                content_included: false,
              },
              {
                id: 'revision:event-1',
                task_id: 'rev-batch-1',
                task_type: 'low_score_revision_batch',
                novel_id: 'novel-1',
                event_type: 'revision_item_failed',
                severity: 'error',
                chapter_number: 2,
                message: '第二章修订失败',
                created_at: '2026-05-11T00:11:00Z',
                content_included: false,
              },
            ],
            summary: {
              event_count: 2,
              error_count: 2,
              warning_count: 0,
            },
            content_included: false,
          }
        }
      })
  }

  it('renders filtered task snapshots and failed chapters', async () => {
    mockInitialLoad()

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(axios.get).toHaveBeenNthCalledWith(1, '/generator/task-snapshots')
    expect(axios.get).toHaveBeenNthCalledWith(2, '/generator/checkpoints')
    expect(axios.get).toHaveBeenNthCalledWith(3, '/generator/task-events?novel_id=novel-1')
    expect(wrapper.text()).toContain('生成')
    expect(wrapper.text()).toContain('任务 task-1')
    expect(wrapper.text()).toContain('已暂停')
    expect(wrapper.text()).toContain('50.0%')
    expect(wrapper.text()).toContain('#4')
    expect(wrapper.text()).toContain('修订批次')
    expect(wrapper.text()).toContain('任务 rev-batch-1')
    expect(wrapper.text()).toContain('条目 1/2')
    expect(wrapper.text()).toContain('LLM 2/4')
    expect(wrapper.text()).toContain('重试失败项')
    expect(wrapper.get('[data-testid="task-stale-badge"]').text()).toContain('心跳超时')
    expect(wrapper.get('[data-testid="task-persisted-badge"]').text()).toContain('已落库')
    expect(wrapper.get('[data-testid="task-recovered-badge"]').text()).toContain('重启恢复')
    expect(wrapper.get('[data-testid="task-recovery-hint"]').text()).toContain('断点恢复')
    expect(wrapper.get('[data-testid="task-diagnostics"]').text()).toContain('事件 2')
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain('任务事件时间线')
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain('章节失败')
    expect(wrapper.get('[data-testid="task-event-timeline"]').text()).toContain('章节修订失败')
    expect(wrapper.text()).toContain('断点 3/6 章')
  })

  it('filters task timeline events through query params', async () => {
    mockInitialLoad()
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          events: [
            {
              id: 'revision:event-filtered',
              task_id: 'rev-batch-1',
              task_type: 'low_score_revision_batch',
              novel_id: 'novel-1',
              event_type: 'revision_item_failed',
              severity: 'error',
              chapter_number: 2,
              message: '第二章修订失败',
              created_at: '2026-05-11T00:11:00Z',
              content_included: false,
            },
          ],
          summary: {
            event_count: 1,
            error_count: 1,
            warning_count: 0,
          },
          filters: {
            task_type: 'low_score_revision_batch',
            severity: 'error',
            event_type: '',
          },
          content_included: false,
        }
      }
    })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.get('[data-testid="event-task-type-filter"]').setValue('low_score_revision_batch')
    await flushPromises()

    expect(axios.get).toHaveBeenLastCalledWith('/generator/task-events?novel_id=novel-1&task_type=low_score_revision_batch')
    expect(wrapper.get('.timeline-list').text()).toContain('章节修订失败')
    expect(wrapper.get('.timeline-list').text()).not.toContain('章节失败，等待断点恢复')
  })

  it('continues paused tasks and refreshes snapshots', async () => {
    mockInitialLoad()
    axios.post.mockResolvedValueOnce({ data: { success: true } })
    axios.get
      .mockResolvedValueOnce({
        data: {
          data: {
            items: [
              {
                task_id: 'task-1',
                task_type: 'generation',
                novel_id: 'novel-1',
                status: 'running',
                is_terminal: false,
                progress_percent: 55,
                summary: {
                  total_chapters: 6,
                  completed_chapters: 3,
                  failed_chapters: 0,
                  failed_chapter_numbers: []
                }
              }
            ]
          }
        }
      })
      .mockResolvedValueOnce({ data: { data: [] } })
      .mockResolvedValueOnce({ data: { data: { events: [] } } })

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
      .mockResolvedValueOnce({ data: { data: { events: [] } } })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.findAll('button').find(button => button.text() === '恢复断点').trigger('click')
    await flushPromises()

    expect(axios.post).toHaveBeenCalledWith('/generator/resume/task-1')
  })

  it('retries failed low-score revision batches through snapshot routes', async () => {
    mockInitialLoad()
    axios.post.mockResolvedValueOnce({ data: { success: true } })
    axios.get
      .mockResolvedValueOnce({ data: { data: { items: [] } } })
      .mockResolvedValueOnce({ data: { data: [] } })
      .mockResolvedValueOnce({ data: { data: { events: [] } } })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.findAll('button').find(button => button.text() === '重试失败项').trigger('click')
    await flushPromises()

    expect(axios.post).toHaveBeenCalledWith('/chapters/revision-batches/rev-batch-1/retry-failed')
  })

  it('loads metadata-only revision batch detail from task snapshots', async () => {
    mockInitialLoad()
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          task_id: 'rev-batch-1',
          task_type: 'low_score_revision_batch',
          content_included: false,
          detail: {
            summary: {
              total_items: 2,
              failed_count: 1,
              pending_count: 0,
            },
            items: [
              {
                chapter_id: 'chapter-2',
                chapter_number: 2,
                title: '第二章',
                execution_status: 'failed',
                error: 'RuntimeError: details redacted',
                content_included: false,
                draft_content_included: false,
                check_result_included: false,
              }
            ]
          }
        }
      }
    })

    const wrapper = mount(GenerationTaskCenter, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    const detailButtons = wrapper.findAll('button').filter(button => button.text() === '查看详情')
    await detailButtons[1].trigger('click')
    await flushPromises()

    expect(axios.get).toHaveBeenCalledWith('/generator/task-snapshots/low_score_revision_batch/rev-batch-1')
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain('第二章')
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain('失败')
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).toContain('RuntimeError: details redacted')
    expect(wrapper.get('[data-testid="task-detail-panel"]').text()).not.toContain('正文')
  })
})
