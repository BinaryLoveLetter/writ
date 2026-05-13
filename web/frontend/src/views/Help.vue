<template>
  <div class="help-page">
    <h1 class="title-gothic">📜 使用指南</h1>
    <p class="help-intro">墨韵阁 · AI驱动的网文创作平台完整功能说明</p>

    <div class="help-divider">
      <span class="hd-line"></span>
      <span class="hd-diamond">◆</span>
      <span class="hd-line"></span>
    </div>

    <div class="help-sections">
      <div
        v-for="(section, idx) in sections"
        :key="idx"
        class="help-section gothic-card"
      >
        <div class="section-header" @click="toggleSection(idx)">
          <div class="section-title-row">
            <span class="section-icon">{{ section.icon }}</span>
            <h3 class="cinnabar-text">{{ section.title }}</h3>
          </div>
          <span class="toggle-icon" :class="{ expanded: expanded[idx] }"
            >▾</span
          >
        </div>
        <div v-if="expanded[idx]" class="section-body">
          <p class="section-desc">{{ section.description }}</p>
          <div
            v-for="(feature, fIdx) in section.features"
            :key="fIdx"
            class="feature-item"
          >
            <div class="feature-name gold-badge">{{ feature.name }}</div>
            <p class="feature-desc">{{ feature.desc }}</p>
            <div v-if="feature.tips" class="feature-tips">
              <span class="tip-label">💡 提示：</span>
              <span>{{ feature.tips }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="help-footer gothic-card">
      <h3 class="cinnabar-text">🔗 快速入口</h3>
      <div class="quick-links">
        <router-link to="/novels" class="quick-link-item">
          <span>📚</span> 创建书卷
        </router-link>
        <router-link to="/references" class="quick-link-item">
          <span>📖</span> 典籍库
        </router-link>
        <router-link to="/editor" class="quick-link-item">
          <span>✍️</span> 砚台
        </router-link>
        <router-link to="/custom-api" class="quick-link-item">
          <span>⚙️</span> 机关术
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";

const expanded = ref({});

function toggleSection(idx) {
  expanded.value[idx] = !expanded.value[idx];
}

const sections = [
  {
    icon: "🏯",
    title: "书阁（仪表盘）",
    description: "平台首页，一览全局创作数据与快捷操作。",
    features: [
      {
        name: "数据总览",
        desc: "展示小说数量、章节总数、总字数、参考作品数四项核心统计，实时更新。",
      },
      {
        name: "快捷操作",
        desc: "四个快捷入口：创建书卷、一键成书、典籍库、机关术。一键成书可快速选择已有小说进行AI全自动生成。",
      },
      {
        name: "最近创作",
        desc: "展示最近编辑的5部小说，显示类型、章节数、字数，点击即可进入小说详情。",
      },
      {
        name: "参考作品",
        desc: "展示最近添加的5部参考作品，方便快速访问。",
      },
    ],
  },
  {
    icon: "📚",
    title: "书卷（小说管理）",
    description: "创建、编辑、管理你的所有小说作品。",
    features: [
      {
        name: "创建小说",
        desc: "点击「创建新小说」按钮，填写标题、作者，选择类型标签（支持多选和自定义输入）。支持13种预设类型：都市、霸道总裁、言情、玄幻、历史、科幻、恐怖、武侠、仙侠、赛博朋克、末世废土、系统流、重生。",
      },
      {
        name: "小说卡片",
        desc: "每部小说以卡片形式展示，显示标题、作者、类型标签和创建日期。点击卡片进入小说详情页。",
      },
      {
        name: "编辑与删除",
        desc: "每张卡片底部有编辑和删除按钮。编辑可修改标题、作者和类型；删除前会弹出确认对话框。",
      },
    ],
  },
  {
    icon: "📖",
    title: "小说详情",
    description: "从小说列表点击进入，管理单部小说的所有内容。",
    features: [
      {
        name: "小说信息",
        desc: "顶部展示小说封面、标题、类型标签、作者和创建日期。提供进入编辑器、生成下一章、一键生成全书、编辑和删除五个操作按钮。",
      },
      {
        name: "统计面板",
        desc: "三张统计卡片：章节数、角色数、总字数，一目了然。",
      },
      {
        name: "章节列表",
        desc: "展示所有章节，每章显示序号、标题、内容预览、字数和更新时间。点击可进入编辑器编辑该章。支持新建章节和删除章节。",
      },
      {
        name: "角色列表",
        desc: "展示该小说的所有角色，显示姓名、角色定位和描述。可跳转到角色管理页面添加新角色。",
      },
      {
        name: "生成下一章",
        desc: "使用AI根据已有章节内容自动生成下一章，生成后可选择立即查看。",
      },
      {
        name: "一键生成全书",
        desc: "打开全书生成器，可设置生成规模（短篇5万字、中篇20万字、长篇50万字、超长篇100万字），AI将自动生成完整大纲和所有章节内容。",
        tips: "生成前请确保已配置好API密钥，且小说已有基本设定信息。",
      },
    ],
  },
  {
    icon: "📖",
    title: "典籍（参考数据库）",
    description: "上传和管理参考作品，AI生成时会学习参考作品的风格和节奏。",
    features: [
      {
        name: "搜索参考",
        desc: "输入关键词进行智能搜索，系统会匹配标题、作者、类型、标签和简介。",
      },
      {
        name: "添加参考",
        desc: "手动添加参考作品，填写标题、作者、剧情类型、标签和简介。",
      },
      {
        name: "批量导入",
        desc: "支持两种方式：①JSON格式粘贴导入（适合结构化数据）；②TXT文件批量上传（适合整本小说原文）。系统自动从文件名和内容提取标题和摘要。",
        tips: "TXT上传支持多文件同时选择，也可拖拽文件到上传区域。",
      },
      {
        name: "预览参考",
        desc: "点击「预览」按钮可查看参考作品的完整内容，包括全文、关键剧情和摘要。",
      },
      {
        name: "热门参考",
        desc: "点击「热门参考」加载系统推荐的高质量参考作品。",
      },
    ],
  },
  {
    icon: "✍️",
    title: "砚台（创作编辑器）",
    description: "核心写作工具，支持手动创作和AI辅助。",
    features: [
      {
        name: "大纲面板",
        desc: "左侧展示章节大纲，方便快速导航和跳转。",
      },
      {
        name: "编辑区域",
        desc: "中央大面积文本编辑区，实时统计字数和段落数。内容自动保存到本地，防止丢失。",
      },
      {
        name: "AI助手",
        desc: "右侧AI助手面板，提供四个智能功能：①生成章节——根据大纲生成完整章节；②续写建议——基于已有内容提供续写方向；③一致性检查——检测人物、情节等是否前后矛盾；④生成总结——提炼当前内容要点。",
        tips: "使用AI功能前需先在「机关术」中配置好API密钥。",
      },
    ],
  },
  {
    icon: "⚙️",
    title: "机关术（API配置）",
    description: "配置AI服务连接，是使用所有AI功能的前提。",
    features: [
      {
        name: "API配置",
        desc: "填写API URL和API Key，系统自动识别提供商（支持MiniMax、OpenAI、DeepSeek、阿里云通义千问、SiliconFlow、智谱AI、月之暗面等）。",
      },
      {
        name: "连接测试",
        desc: "点击「测试连接」验证API是否可用，成功后会显示可用模型列表。",
      },
      {
        name: "模型选择",
        desc: "测试成功后可从可用模型列表中选择，也可手动输入模型名称。",
      },
      {
        name: "保存配置",
        desc: "测试通过后点击「保存配置」，配置将持久化保存，重启后仍然有效。",
        tips: "推荐使用MiniMax-M2.7模型，对中文网文生成效果最佳。",
      },
    ],
  },
  {
    icon: "🗄️",
    title: "藏经（数据管理）",
    description: "备份和导出你的创作数据，确保作品安全。",
    features: [
      {
        name: "数据备份",
        desc: "一键备份所有小说、章节、角色和参考数据，生成JSON格式备份文件下载到本地。",
      },
      {
        name: "数据恢复",
        desc: "从备份文件恢复数据，可选择覆盖或合并。",
      },
      {
        name: "导出作品",
        desc: "将单部小说导出为TXT格式，方便在其他平台发布或存档。",
      },
    ],
  },
  {
    icon: "🚀",
    title: "一键成书",
    description: "AI全自动生成完整小说，支持从短篇到超长篇多种规模。",
    features: [
      {
        name: "小说规模",
        desc: "五种预设规模可选：20万短故事（67章·3卷）、50万中篇（125章·5卷）、80万长篇（200章·6卷）、100万超长篇（250章·8卷）、200万史诗（500章·10卷），也支持自定义。首次使用建议从20万短故事开始体验效果。",
        tips: "规模越大，生成时间越长，对API稳定性要求越高。100万字以上建议分多次生成。",
      },
      {
        name: "每章字数",
        desc: "AI生成时的目标字数，实际会有±20%浮动。2000字适合快节奏爽文，3000字是主流网文章节长度，4000字以上适合细节丰富的正剧。",
      },
      {
        name: "创意度（0-1）",
        desc: '即AI的"想象力开关"，对应大模型的temperature参数。0-0.3保守：严格按大纲，稳定但平淡；0.4-0.6平衡：适度发挥；0.7-0.8推荐：最佳平衡点，既有创意又不失控；0.9-1.0奔放：大幅发挥，可能偏离大纲。',
        tips: "新手首选0.7-0.8。创意度越高结果越不可预测，如果情节跑偏请降低创意度重试。",
      },
      {
        name: "生成模式",
        desc: "顺序生成：写完第1章再写第2章，AI知道前文，情节连贯（推荐）；并发生成：同时写多章，速度快但各章可能缺乏呼应。20万字以下差别不大，50万字以上强烈推荐顺序生成。",
      },
      {
        name: "上下文窗口",
        desc: 'AI的"记忆长度"，即生成每章时参考的前文章节数。1-3章：适合快节奏爽文，但可能前后不一致；5-8章：推荐，人物和情节更连贯；10-20章：连贯性最好，但Token消耗更多、费用更高。',
        tips: "短篇建议3章，长篇建议5-8章即可。窗口越大成本越高。",
      },
      {
        name: "质量检查",
        desc: "每章生成后自动检查人物一致性、情节逻辑等，发现问题会自动重试。建议开启。",
      },
      {
        name: "卷级摘要",
        desc: "每卷结束后自动生成摘要，下一卷生成时参考，保持跨卷情节连贯。50万字以上强烈建议开启。",
      },
      {
        name: "生成流程",
        desc: "①AI生成全书大纲 → ②按卷生成详细章节大纲 → ③逐章生成正文内容 → ④自动保存到数据库。全程可视化进度展示。",
        tips: "生成超长篇作品耗时较长，期间可切换到其他页面，生成在后台继续。AI生成内容建议人工润色后再发布。",
      },
    ],
  },
  {
    icon: "🧠",
    title: "规则体系（AI写作引擎）",
    description:
      "平台内置专业网文写作规则引擎，从硬约束到软引导，全方位控制AI生成质量，降低AI感，提升追更感。",
    features: [
      {
        name: "三层规则架构",
        desc: "第一层·硬约束：角色铁律、世界观一致性、情节因果律，必须遵守，违反则自动重试。第二层·软引导：题材专属规则、爽点轮换建议、节奏模板，引导AI写出更符合网文特征的内容。第三层·反AI感规则：禁止机械连接词、模板化表达、过度解释，让AI写出真人作家的手笔。",
      },
      {
        name: "题材自适应",
        desc: '系统自动识别小说题材（玄幻、仙侠、都市、悬疑、言情、末世、科幻、无限流），注入对应的专属写作规则。每种题材都有：前10章节奏模板、核心规则、爽点轮换库、常见毒点警示。例如玄幻题材会注入"升级路径要清晰""每次升级必须有代价"等规则。',
        tips: "创建小说时选择正确的类型标签，系统会自动匹配最合适的写作规则。",
      },
      {
        name: "黄金三章规则",
        desc: "第1-3章自动启用黄金三章规则：第一章前500字必须出现核心危机，主角必须露出差异化标签，章尾必须有问题型钩子；第二章交代目标、扩大世界、提升危险；第三章做第一次翻盘或转折，明确阶段主线。",
      },
      {
        name: "长篇连载规则",
        desc: "50章以上自动启用长篇连载规则：分阶段目标管理（短/中/长目标）、每卷必须具备的6要素（卖点、目标、敌人、高潮、解决、新悬念）、爽点轮换防疲劳、伏笔管理、中期防塌、后期防崩。",
      },
      {
        name: "章节自检",
        desc: "每章生成后自动进行10项自检：目标明确性、阻力具体性、变化点、情绪重点、章尾钩子、设定堆积、对话功能、重复问题、AI痕迹、爽点/情绪点。质量分低于80分时自动触发AI深度自检，给出评分和修改建议。也可手动点击章节旁的📋按钮触发自检。",
        tips: '自检评级分4档：优秀（绿色）、良好（蓝色）、合格（黄色）、需修改（红色）。建议对"需修改"的章节进行人工润色。',
      },
      {
        name: "质量检查",
        desc: "自动检测AI痕迹（机械连接词、模板化表达）、模板化程度、情节变化点、章尾钩子、字数达标率。综合评分低于60分自动重试生成。",
      },
      {
        name: "参考风格注入",
        desc: "上传参考作品后，系统自动提取6维风格特征（语言风格、节奏特征、角色模式、剧情模式、模仿建议、叙事视角），在生成时注入参考风格，让AI模仿指定作家的写作风格。",
      },
    ],
  },
  {
    icon: "📋",
    title: "章节自检详解",
    description: "AI深度自检系统，帮助发现章节中的问题，提供针对性修改建议。",
    features: [
      {
        name: "自动自检",
        desc: "一键成书生成过程中，质量分在60-80之间的章节会自动触发AI深度自检。自检结果保存在数据库中，可随时查看。",
      },
      {
        name: "手动自检",
        desc: "在小说详情页的章节列表中，每章右侧有📋按钮，点击可手动触发AI自检。自检会消耗API额度，请按需使用。",
      },
      {
        name: "查看自检报告",
        desc: "已自检的章节会显示评级标签（优秀/良好/合格/需修改），点击🔍按钮可查看完整自检报告，包含10项评分和修改建议。",
      },
      {
        name: "10项自检指标",
        desc: "①目标明确性：主角想做什么？②阻力具体性：谁在阻止？③变化点：章尾和开头是否不同？④情绪重点：有没有值得记住的点？⑤章尾钩子：为什么要继续读？⑥设定堆积：有没有大段设定？⑦对话功能：对话是否承担功能？⑧重复问题：有没有重复表达？⑨AI痕迹：有没有机械感？⑩爽点/情绪点：有没有铺垫后兑现？",
        tips: '重点关注"需修改"的指标，这些是最影响读者体验的问题。',
      },
    ],
  },
];
</script>

<style scoped>
.help-page {
  animation: fadeInUp 0.5s ease-in;
}

.help-intro {
  color: var(--ink-light);
  font-size: 14px;
  margin: 8px 0 0;
  letter-spacing: 2px;
}

.help-divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin: 20px 0 24px;
}

.hd-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--border-gold));
}

.hd-line:last-child {
  background: linear-gradient(90deg, var(--border-gold), transparent);
}

.hd-diamond {
  color: var(--gold-accent);
  font-size: 10px;
  text-shadow: 0 0 8px rgba(212, 168, 67, 0.4);
}

.help-sections {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 24px;
}

.help-section {
  padding: 0;
  cursor: pointer;
}

.help-section:hover {
  transform: none;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 20px;
}

.section-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.section-icon {
  font-size: 22px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  letter-spacing: 2px;
}

.toggle-icon {
  color: var(--ink-light);
  font-size: 16px;
  transition: transform 0.3s;
}

.toggle-icon.expanded {
  transform: rotate(180deg);
}

.section-body {
  padding: 0 20px 20px;
  border-top: 1px solid var(--border-ink);
}

.section-desc {
  color: var(--ink-light);
  font-size: 14px;
  line-height: 1.8;
  margin: 16px 0;
  letter-spacing: 1px;
}

.feature-item {
  margin-bottom: 16px;
  padding: 12px 14px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  border: 1px solid transparent;
  transition: border-color 0.2s;
}

.feature-item:hover {
  border-color: var(--border-gold);
}

.feature-name {
  margin-bottom: 8px;
  font-size: 13px;
}

.feature-desc {
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.8;
  margin: 0;
  letter-spacing: 0.5px;
}

.feature-tips {
  margin-top: 8px;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.06);
  border-left: 2px solid var(--gold-accent);
  border-radius: 0 4px 4px 0;
  font-size: 12px;
  color: var(--gold-light);
  line-height: 1.6;
}

.tip-label {
  font-weight: 600;
}

.help-footer {
  padding: 20px;
}

.help-footer h3 {
  margin: 0 0 16px;
  font-size: 16px;
  letter-spacing: 2px;
}

.quick-links {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.quick-link-item {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 12px;
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  color: var(--gold-light);
  text-decoration: none;
  font-size: 13px;
  letter-spacing: 1px;
  transition: all 0.3s;
}

.quick-link-item:hover {
  background: rgba(212, 168, 67, 0.08);
  border-color: var(--gold-accent);
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

.gold-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  background: linear-gradient(
    135deg,
    rgba(212, 168, 67, 0.15),
    rgba(212, 168, 67, 0.05)
  );
  border: 1px solid var(--border-gold);
  border-radius: 3px;
  color: var(--gold-light);
  font-size: 12px;
  letter-spacing: 1px;
}

@media (max-width: 768px) {
  .quick-links {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
