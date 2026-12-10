export const SCALE_PRESETS = [
  { value: "short_story", label: "20万短故事", detail: "67章·3卷", icon: "📖" },
  { value: "novella", label: "50万中篇", detail: "125章·5卷", icon: "📚" },
  { value: "novel", label: "80万长篇", detail: "200章·6卷", icon: "🗡" },
  { value: "long_novel", label: "100万超长篇", detail: "250章·8卷", icon: "⚔" },
  { value: "epic", label: "200万史诗", detail: "500章·10卷", icon: "👑" },
  { value: "documentary", label: "纪实七卷本", detail: "70章·7卷", icon: "🔮" },
  {
    value: "observation_210",
    label: "观察录210篇",
    detail: "210篇·7卷",
    icon: "◈",
  },
  { value: "custom", label: "自定义", detail: "自由配置", icon: "⚙" },
];

export const PRESET_CONFIGS = {
  short_story: {
    total_chapters: 67,
    chapter_length: 3000,
    volumes: 3,
    chapters_per_volume: 22,
  },
  novella: {
    total_chapters: 125,
    chapter_length: 4000,
    volumes: 5,
    chapters_per_volume: 25,
  },
  novel: {
    total_chapters: 200,
    chapter_length: 4000,
    volumes: 6,
    chapters_per_volume: 33,
  },
  long_novel: {
    total_chapters: 250,
    chapter_length: 4000,
    volumes: 8,
    chapters_per_volume: 31,
  },
  epic: {
    total_chapters: 500,
    chapter_length: 4000,
    volumes: 10,
    chapters_per_volume: 50,
  },
  documentary: {
    total_chapters: 70,
    chapter_length: 3000,
    volumes: 7,
    chapters_per_volume: 10,
  },
  observation_210: {
    total_chapters: 210,
    chapter_length: 3000,
    volumes: 7,
    chapters_per_volume: 30,
  },
};

export const VOLUME_PRESET_MAP = {
  short_story: "短篇(20章)",
  novella: "中篇(50章)",
  novel: "长篇(100章)",
  long_novel: "超长篇(200章)",
  epic: "超长篇(200章)",
  documentary: "纪实七卷本",
  observation_210: "持刃观生观察录(210篇)",
};

export const DEFAULT_GENERATOR_CONFIG = {
  total_chapters: 67,
  chapter_length: 3000,
  creativity: 0.7,
  max_concurrent: 3,
  enable_quality_check: true,
  strict_publish_gate: false,
  long_serial_mode: false,
  auto_retry: true,
  max_retries: 2,
  api_rate_limit: 10,
  sequential_generation: true,
  context_window: 5,
  enable_volume_summary: true,
  chapter_timeout_seconds: 600,
};

export function applyPresetConfig(config, scale, preset) {
  if (!preset) return;
  config.total_chapters = preset.total_chapters;
  config.chapter_length = preset.chapter_length;
  config.sequential_generation = true;
  config.context_window = scale === "short_story" ? 3 : 5;
  config.enable_volume_summary = true;
}

export function estimatedWordsForConfig(config) {
  return ((config.total_chapters * config.chapter_length) / 10000).toFixed(0);
}

export function scaleLabel(scale, presets = SCALE_PRESETS) {
  const found = presets.find((preset) => preset.value === scale);
  return found ? found.label : "自定义";
}

export function isGeneratorConfigValid(config) {
  const maxTotalChapters = config.long_serial_mode ? 5000 : 1000;
  return (
    config.total_chapters >= 1 &&
    config.total_chapters <= maxTotalChapters &&
    config.chapter_length >= 1000 &&
    config.chapter_length <= 10000 &&
    config.chapter_timeout_seconds >= 60 &&
    config.chapter_timeout_seconds <= 3600
  );
}

export function estimatedGenerationTime(config) {
  const minutesPerChapter = config.sequential_generation ? 3 : 1.5;
  const minutes = config.total_chapters * minutesPerChapter;
  if (minutes < 60) return `${Math.round(minutes)}分钟`;
  const hours = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  return `${hours}小时${mins > 0 ? mins + "分钟" : ""}`;
}

export function estimatedGenerationCost(config) {
  const totalTokens = config.total_chapters * config.chapter_length * 1.5;
  return ((totalTokens / 1000) * 0.005).toFixed(2);
}
