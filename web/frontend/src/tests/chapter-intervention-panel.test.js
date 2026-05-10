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
  }

  it('loads and renders chapter intervention summaries', async () => {
    mockInterventions()

    const wrapper = mount(ChapterInterventionPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(axios.get).toHaveBeenCalledWith('/chapters/interventions/novel-1')
    expect(wrapper.text()).toContain('章节人工干预')
    expect(wrapper.text()).toContain('#1 第一章')
    expect(wrapper.text()).toContain('chapter.low_word_count')
    expect(wrapper.text()).toContain('扩写本章')
    expect(wrapper.text()).toContain('自检 good')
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
