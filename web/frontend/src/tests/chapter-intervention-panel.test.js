import { mount, flushPromises } from '@vue/test-utils'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import ChapterInterventionPanel from '../components/ChapterInterventionPanel.vue'

vi.mock('../utils/axios', () => ({
  default: {
    get: vi.fn(),
  }
}))

vi.mock('../utils/toast', () => ({
  showToast: vi.fn()
}))

import axios from '../utils/axios'

describe('ChapterInterventionPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  function mockInterventions() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          summary: {
            total: 2,
            blocker: 1,
            warning: 1,
            ready: 0,
            llm_calls: false,
          },
          chapters: [
            {
              chapter_id: 'chapter-1',
              chapter_number: 1,
              title: '第一章',
              word_count: 800,
              target_words: 1200,
              has_self_check: false,
              issue_count: 1,
              priority: 'blocker',
              issues: [
                {
                  code: 'chapter.low_word_count',
                  suggestion: '扩写本章',
                }
              ],
            },
            {
              chapter_id: 'chapter-2',
              chapter_number: 2,
              title: '第二章',
              word_count: 1100,
              target_words: 1200,
              has_self_check: true,
              self_check_rating: 'good',
              issue_count: 0,
              priority: 'warning',
              issues: [],
            }
          ]
        }
      }
    })
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          content_included: false,
          summary: {
            total_chapters: 2,
            checked_count: 1,
            coverage_pct: 50,
            missing_count: 1,
            invalid_count: 0,
            low_score_count: 0,
            ok_count: 1,
            min_required_score: 75,
            needs_action: true
          },
          actions: [
            {
              type: 'run_missing_self_checks',
              label: '补齐缺失自检',
              count: 1,
              requires_llm: true
            }
          ],
          chapters: [
            {
              chapter_id: 'chapter-1',
              chapter_number: 1,
              title: '第一章',
              status: 'missing',
              action: { label: '运行章节自检' }
            },
            {
              chapter_id: 'chapter-2',
              chapter_number: 2,
              title: '第二章',
              status: 'ok',
              action: { label: '查看自检结果' }
            }
          ]
        }
      }
    })
  }

  it('loads and renders chapter intervention summaries', async () => {
    mockInterventions()

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(axios.get).toHaveBeenCalledWith('/chapters/interventions/novel-1')
    expect(axios.get).toHaveBeenCalledWith('/chapters/self-check-plan/novel-1')
    expect(wrapper.text()).toContain('章节人工干预')
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain('50% 覆盖')
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain('补齐缺失自检 1')
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain('需 LLM')
    expect(wrapper.text()).toContain('#1 第一章')
    expect(wrapper.text()).toContain('chapter.low_word_count')
    expect(wrapper.text()).toContain('扩写本章')
    expect(wrapper.text()).toContain('自检 good')
  })

  it('renders the self-check plan when intervention chapters are empty', async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          summary: { total: 0, blocker: 0, warning: 0, ready: 0 },
          chapters: []
        }
      }
    })
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          content_included: false,
          summary: {
            total_chapters: 1,
            checked_count: 0,
            coverage_pct: 0,
            missing_count: 1,
            invalid_count: 0,
            low_score_count: 0,
            ok_count: 0,
            min_required_score: 75,
            needs_action: true
          },
          actions: [
            { type: 'run_missing_self_checks', label: '补齐缺失自检', count: 1, requires_llm: true }
          ],
          chapters: [
            {
              chapter_id: 'chapter-1',
              chapter_number: 1,
              title: '第一章',
              status: 'missing',
              action: { label: '运行章节自检' }
            }
          ]
        }
      }
    })

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(wrapper.find('.intervention-empty').exists()).toBe(false)
    expect(wrapper.get('[data-testid="self-check-plan"]').text()).toContain('补齐缺失自检 1')
    expect(wrapper.find('.intervention-list').exists()).toBe(false)
  })

  function mockQueue(actionType = 'run_missing_self_checks', chapterNumber = 1, status = 'missing') {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          action_type: actionType,
          llm_calls: false,
          content_included: false,
          dry_run: true,
          summary: {
            total_items: 1,
            estimated_llm_calls: status === 'low_score' ? 0 : 1,
            revision_count: status === 'low_score' ? 1 : 0,
            requires_user_confirmation: status !== 'low_score',
            first_chapter_number: chapterNumber,
            first_status: status
          },
          items: [
            {
              chapter_id: `chapter-${chapterNumber}`,
              chapter_number: chapterNumber,
              title: chapterNumber === 1 ? '第一章' : '第二章',
              status,
              next_step_label: status === 'low_score' ? '修订后重跑自检' : '运行章节自检',
              llm_required_for_next_step: status !== 'low_score',
              requires_revision: status === 'low_score'
            }
          ],
          safeguards: {
            no_llm_calls: true,
            no_content_returned: true,
            requires_explicit_execution: true
          }
        }
      }
    })
  }

  it('previews the queue before opening self-check plan action targets', async () => {
    mockInterventions()
    mockQueue('run_missing_self_checks', 1, 'missing')

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.get('[data-testid="self-check-action-run_missing_self_checks"]').trigger('click')
    await flushPromises()

    expect(axios.get).toHaveBeenCalledWith('/chapters/self-check-queue/novel-1', {
      params: { action_type: 'run_missing_self_checks', limit: 8 }
    })
    expect(wrapper.get('[data-testid="self-check-queue"]').text()).toContain('预计 1 次 LLM')
    await wrapper.get('[data-testid="self-check-queue-open-first"]').trigger('click')
    expect(wrapper.emitted('open-chapter')).toEqual([[1]])
  })

  it('previews the first low-score chapter from the low-score action', async () => {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          summary: { total: 0, blocker: 0, warning: 0, ready: 0 },
          chapters: []
        }
      }
    })
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          content_included: false,
          summary: {
            total_chapters: 2,
            checked_count: 2,
            coverage_pct: 100,
            missing_count: 0,
            invalid_count: 0,
            low_score_count: 1,
            ok_count: 1,
            min_required_score: 75,
            needs_action: true
          },
          actions: [
            { type: 'revise_low_score_chapters', label: '修订低分章节', count: 1, requires_llm: false }
          ],
          chapters: [
            { chapter_id: 'chapter-1', chapter_number: 1, title: '第一章', status: 'ok', action: { label: '查看自检结果' } },
            { chapter_id: 'chapter-2', chapter_number: 2, title: '第二章', status: 'low_score', action: { label: '修订后重跑自检' } }
          ]
        }
      }
    })

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    mockQueue('revise_low_score_chapters', 2, 'low_score')
    await wrapper.get('[data-testid="self-check-action-revise_low_score_chapters"]').trigger('click')
    await flushPromises()

    expect(wrapper.get('[data-testid="self-check-queue"]').text()).toContain('预计 0 次 LLM')
    await wrapper.get('[data-testid="self-check-queue-item"]').trigger('click')
    expect(wrapper.emitted('open-chapter')).toEqual([[2]])
  })

  it('emits chapter actions', async () => {
    mockInterventions()

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    const buttons = wrapper.findAll('button')
    await buttons.find(button => button.text() === '编辑').trigger('click')
    await buttons.find(button => button.text() === '清单').trigger('click')
    await buttons.find(button => button.text() === '审计').trigger('click')

    expect(wrapper.emitted('open-chapter')).toEqual([[1]])
    expect(wrapper.emitted('run-checklist')).toEqual([[1]])
    expect(wrapper.emitted('run-quality-check')).toEqual([[1]])
  })
})
