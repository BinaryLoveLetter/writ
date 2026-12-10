import { mount } from "@vue/test-utils";
import GeneratorConfig from "../components/GeneratorConfig.vue";

export function mountConfig(overrides = {}) {
  return mount(GeneratorConfig, {
    props: {
      scalePresets: [
        { value: "short", icon: "📘", label: "20万短故事", detail: "67章" },
        { value: "long", icon: "📚", label: "百万长篇", detail: "330章" },
      ],
      selectedScale: "short",
      config: {
        total_chapters: 67,
        chapter_length: 3000,
        creativity: 0.7,
        sequential_generation: true,
        max_concurrent: 3,
        context_window: 6,
        chapter_timeout_seconds: 600,
        enable_quality_check: true,
        strict_publish_gate: false,
        long_serial_mode: false,
        auto_retry: true,
        enable_volume_summary: false,
      },
      volumeList: [
        {
          volume_number: 1,
          title: "初入江湖",
          start_chapter: 1,
          end_chapter: 20,
        },
      ],
      volumeCount: 1,
      estimatedWords: "20.1",
      currentScaleLabel: "20万短故事",
      estimatedTime: "约2小时",
      estimatedCost: "12.50",
      generationReadiness: null,
      generationReadinessRunning: false,
      ...overrides,
    },
  });
}
