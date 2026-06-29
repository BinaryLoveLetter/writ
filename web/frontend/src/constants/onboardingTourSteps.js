export const ONBOARDING_TOUR_STEPS = [
  {
    title: "👋 欢迎来到天章云锦",
    description:
      "这是一个强大的AI辅助创作工具，支持百万字长篇自动生成。让我带你快速了解核心功能，只需1分钟。",
    target: null,
  },
  {
    title: "📚 创建你的第一部小说",
    description:
      "点击这里进入小说管理，创建小说并设置标题、类型。支持20万短故事到100万超长篇。",
    target: 'a[href="/novels"]',
  },
  {
    title: "📖 参考数据库",
    description:
      "上传你喜欢的网文作为参考，AI生成时会学习参考作品的风格和节奏。支持批量上传TXT文件。",
    target: 'a[href="/references"]',
  },
  {
    title: "⚙️ 配置AI助手",
    description:
      "设置API密钥，让AI帮你生成大纲和章节。支持MiniMax、DeepSeek等多家提供商。",
    target: 'a[href="/custom-api"]',
  },
  {
    title: "✍️ 创作编辑器",
    description: "在编辑器中创作，AI会实时提供续写建议、一致性检查等智能辅助。",
    target: 'a[href="/editor"]',
  },
  {
    title: "🗄️ 数据管理",
    description: "随时备份你的作品，支持自动备份和手动导出，永不丢失心血。",
    target: 'a[href="/database"]',
  },
];
