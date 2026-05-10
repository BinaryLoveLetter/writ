import { mount, flushPromises } from '@vue/test-utils'
import { describe, it, expect, beforeEach, vi } from 'vitest'
import PublishReadinessPanel from '../components/PublishReadinessPanel.vue'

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

describe('PublishReadinessPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  function mockReadiness() {
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          passed: false,
          score: 42,
          novel_id: 'novel-1',
          novel_title: '测试小说',
          summary: {
            target_chapters: 5,
            written_chapters: 3,
            progress_pct: 60,
            overall_health: 72,
            hook_rate: 50,
            conflict_rate: 40,
            outline_count: 2,
            character_count: 1,
            self_check_count: 0,
            avg_slop_score: 3.5,
            blockers: 1,
            warnings: 1
          },
          issues: [
            {
              code: 'progress.incomplete',
              severity: 'blocker',
              message: 'Progress is below required threshold.',
              suggestion: 'Finish missing chapters.',
              chapter_number: null,
              evidence: ''
            },
            {
              code: 'chapter.low_word_count',
              severity: 'warning',
              message: 'Chapter 2 is short.',
              suggestion: 'Expand the chapter.',
              chapter_number: 2,
              evidence: 'short sample'
            }
          ]
        }
      }
    })
  }

  it('loads and renders readiness summary and issues', async () => {
    mockReadiness()

    const wrapper = mount(PublishReadinessPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    expect(axios.get).toHaveBeenCalledWith('/novels/novel-1/publish-readiness')
    expect(wrapper.get('[data-testid="readiness-status"]').text()).toContain('42')
    expect(wrapper.text()).toContain('未通过')
    expect(wrapper.text()).toContain('progress.incomplete')
    expect(wrapper.text()).toContain('chapter.low_word_count')
    expect(wrapper.text()).toContain('#2')
  })

  it('emits a chapter number from issue chapter links', async () => {
    mockReadiness()

    const wrapper = mount(PublishReadinessPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.get('[data-testid="readiness-chapter-link"]').trigger('click')

    expect(wrapper.emitted('open-chapter-number')).toEqual([[2]])
  })

  it('loads threshold guide on demand', async () => {
    mockReadiness()
    axios.get.mockResolvedValueOnce({
      data: {
        data: {
          llm_calls: false,
          thresholds: [
            {
              name: 'min_progress_pct',
              value: 100,
              unit: 'percent',
              severity: 'blocker',
              issue_code: 'progress.incomplete',
              meaning: 'Minimum completion required.'
            }
          ],
          fixed_checks: [
            {
              issue_code: 'chapters.none',
              severity: 'blocker',
              meaning: 'At least one chapter must exist.'
            }
          ]
        }
      }
    })

    const wrapper = mount(PublishReadinessPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.get('[data-testid="readiness-threshold-toggle"]').trigger('click')
    await flushPromises()

    expect(axios.get).toHaveBeenNthCalledWith(2, '/novels/publish-readiness/thresholds')
    expect(wrapper.get('[data-testid="readiness-thresholds"]').text()).toContain('不调用 LLM')
    expect(wrapper.text()).toContain('min_progress_pct')
    expect(wrapper.text()).toContain('chapters.none')
  })

  it('saves a manual calibration record without manuscript content', async () => {
    mockReadiness()
    const calibrationReport = {
      total_records: 1,
      verdict_counts: { pass: 0, needs_edit: 1, reject: 0 },
      score_delta_avg: -12,
      threshold_advice: [
        { level: 'warning', message: '建议提高健康分。' }
      ],
      records: [
        {
          id: 'calibration-1',
          manual_verdict: 'needs_edit',
          readiness_score: 42,
          issue_tags: ['节奏慢']
        }
      ]
    }
    axios.get
      .mockResolvedValueOnce({ data: { data: calibrationReport } })
      .mockResolvedValueOnce({ data: { data: calibrationReport } })
    axios.post.mockResolvedValueOnce({
      data: {
        data: {
          id: 'calibration-1',
          manual_verdict: 'needs_edit'
        }
      }
    })

    const wrapper = mount(PublishReadinessPanel, {
      props: { novelId: 'novel-1' }
    })
    await flushPromises()

    await wrapper.get('[data-testid="readiness-calibration-toggle"]').trigger('click')
    await flushPromises()
    await wrapper.get('[data-testid="calibration-verdict"]').setValue('reject')
    await wrapper.get('[data-testid="calibration-reviewer"]').setValue('tester')
    await wrapper.get('[data-testid="calibration-tags"]').setValue('节奏慢, 人设弱')
    await wrapper.get('[data-testid="calibration-notes"]').setValue('只保存结论，不粘贴正文')
    await wrapper.get('[data-testid="calibration-submit"]').trigger('click')
    await flushPromises()

    expect(axios.post).toHaveBeenCalledWith('/novels/novel-1/publish-calibrations', {
      manual_verdict: 'reject',
      reviewer: 'tester',
      notes: '只保存结论，不粘贴正文',
      issue_tags: ['节奏慢', '人设弱']
    })
    expect(wrapper.get('[data-testid="calibration-saved"]').text()).toContain('已保存')
    expect(wrapper.get('[data-testid="calibration-report"]').text()).toContain('校准摘要')
    expect(wrapper.get('[data-testid="calibration-report"]').text()).toContain('建议提高健康分')
  })
})
