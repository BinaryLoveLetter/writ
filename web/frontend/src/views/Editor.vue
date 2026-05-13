<template>
  <div class="editor-page">
    <div class="editor-topbar">
      <div class="topbar-left">
        <button class="btn-gothic btn-small" aria-label="返回" @click="goBack">
          ← 返回
        </button>
        <h2 v-if="currentChapter" class="title-gothic">
          {{ currentChapter.title }}
        </h2>
        <h2 v-else class="title-gothic">✍️ 创作编辑器</h2>
      </div>
      <div class="topbar-right">
        <span class="word-count">字数: {{ content.length }}</span>
        <button
          class="btn-gothic btn-primary"
          data-testid="save-chapter"
          aria-label="保存"
          @click="saveContent"
        >
          💾 保存
        </button>
        <button
          class="btn-gothic"
          data-testid="toggle-ai-panel"
          aria-label="AI助手"
          @click="showAIPanel = !showAIPanel"
        >
          🤖 AI助手
        </button>
      </div>
    </div>
    <SaveIndicator :status="saveIndicatorStatus" />

    <div class="editor-layout">
      <aside
        class="outline-panel gothic-card"
        :class="{ 'mobile-show': mobileTab === 'chapters' }"
      >
        <h3>📋 章节列表</h3>
        <div v-if="chapterList.length === 0" class="empty-chapters">
          暂无章节
        </div>
        <div v-else class="chapter-nav">
          <div
            v-for="(ch, index) in chapterList"
            :key="ch.id"
            class="chapter-nav-item"
            :class="{
              active: currentChapterId === ch.id,
              dragging: dragIndex === index,
              'drag-over': dragOverIndex === index,
            }"
            draggable="true"
            @click="switchChapter(ch)"
            @dragstart="onDragStart($event, index)"
            @dragover.prevent="onDragOver($event, index)"
            @dragleave="onDragLeave"
            @drop="onDrop($event, index)"
            @dragend="onDragEnd"
          >
            <span class="ch-drag">⠿</span>
            <span class="ch-num">#{{ ch.chapter_number }}</span>
            <span class="ch-title">{{ ch.title || "未命名" }}</span>
            <span class="ch-words">{{ ch.word_count || 0 }}字</span>
          </div>
        </div>
        <button
          class="btn-gothic btn-small"
          style="margin-top: 12px; width: 100%"
          aria-label="新建章节"
          @click="createNewChapter"
        >
          ➕ 新建章节
        </button>
      </aside>

      <main class="editor-main">
        <div class="editor-container gothic-card">
          <div v-if="currentChapter" class="chapter-title-input">
            <input
              v-model="chapterTitle"
              placeholder="章节标题"
              class="title-input"
              data-testid="chapter-title"
            />
          </div>
          <textarea
            v-model="content"
            class="editor-textarea"
            data-testid="chapter-editor"
            placeholder="在这里开始您的创作...&#10;&#10;让文字流淌，让故事诞生... 🩸"
            @keydown="handleEditorKeydown"
          ></textarea>

          <div
            v-if="moodImageUrl"
            class="mood-image-overlay"
            @click="moodImageUrl = ''"
          >
            <img :src="moodImageUrl" alt="氛围配图" class="mood-image" />
            <div class="mood-image-close">✕ 关闭</div>
          </div>

          <div class="editor-stats">
            <span>字数: {{ content.length }}</span>
            <span>段落: {{ paragraphs }}</span>
          </div>
        </div>
      </main>

      <aside
        v-if="showAIPanel"
        class="ai-panel gothic-card"
        :class="{ 'mobile-show': mobileTab === 'ai' }"
      >
        <h3>🤖 AI助手</h3>

        <div class="ai-tabs">
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'actions' }"
            @click="aiTab = 'actions'"
          >
            操作
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'context' }"
            @click="
              aiTab = 'context';
              loadContextPreview();
            "
          >
            上下文
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'quality' }"
            @click="
              aiTab = 'quality';
              loadQualityReport();
            "
          >
            质量
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'foreshadow' }"
            @click="
              aiTab = 'foreshadow';
              loadForeshadows();
            "
          >
            伏笔
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'branch' }"
            @click="
              aiTab = 'branch';
              loadBranchStatus();
            "
          >
            分支
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'tkg' }"
            @click="
              aiTab = 'tkg';
              loadTKGData();
            "
          >
            图谱
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'reader' }"
            @click="
              aiTab = 'reader';
              loadReaderSim();
            "
          >
            读者
          </button>
          <button
            class="ai-tab"
            :class="{ active: aiTab === 'publish' }"
            @click="aiTab = 'publish'"
          >
            出版
          </button>
        </div>

        <div v-if="aiTab === 'actions'" class="ai-actions">
          <button
            class="btn-gothic btn-small"
            data-testid="ai-generate-chapter"
            :disabled="aiLoading"
            aria-label="生成章节"
            @click="generateChapter"
          >
            ✨ 生成章节
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="流式续写"
            @click="aiContinueStream"
          >
            🔥 流式续写
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="续写建议"
            @click="suggestContinuation"
          >
            💡 续写建议
          </button>
          <button
            class="btn-gothic btn-small"
            aria-label="一致性检查"
            @click="checkConsistency"
          >
            🔍 一致性检查
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="生成总结"
            @click="summarizeText"
          >
            📝 生成总结
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="细节扩写"
            @click="expandSelection('detail')"
          >
            🎨 细节扩写
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="情感扩写"
            @click="expandSelection('emotion')"
          >
            💕 情感扩写
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="动作扩写"
            @click="expandSelection('action')"
          >
            ⚔️ 动作扩写
          </button>
          <button
            class="btn-gothic btn-small"
            data-testid="ai-self-check-chapter"
            :disabled="aiLoading"
            aria-label="章节自检"
            @click="selfCheckChapter"
          >
            🩺 章节自检
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="AI痕迹检测"
            @click="antiSlopCheck"
          >
            🧹 AI痕迹检测
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="AI检测评分"
            @click="aiDetectChapter"
          >
            🎯 AI检测评分
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="规则审查"
            @click="ruleAuditCheck"
          >
            📏 规则审查
          </button>
          <button
            class="btn-gothic btn-small"
            aria-label="语音旁白"
            @click="toggleSpeech"
          >
            {{ isSpeaking ? "⏹️ 停止朗读" : "🔊 语音旁白" }}
          </button>
          <button
            class="btn-gothic btn-small"
            :disabled="aiLoading"
            aria-label="氛围配图"
            @click="generateMoodImage"
          >
            🖼️ 氛围配图
          </button>
          <div class="quick-pipeline">
            <h4>🚀 一键创作流程</h4>
            <div class="pipeline-steps">
              <button
                class="btn-gothic btn-small pipeline-step"
                aria-label="Step1"
                @click="generateChecklist"
              >
                1️⃣ 生成Checklist
              </button>
              <span class="pipeline-arrow">→</span>
              <button
                class="btn-gothic btn-small pipeline-step"
                :disabled="aiLoading"
                aria-label="Step2"
                @click="generateChapter"
              >
                2️⃣ 生成章节
              </button>
              <span class="pipeline-arrow">→</span>
              <button
                class="btn-gothic btn-small pipeline-step"
                aria-label="Step3"
                @click="checkConsistency"
              >
                3️⃣ 质量检查
              </button>
              <span class="pipeline-arrow">→</span>
              <button
                class="btn-gothic btn-small pipeline-step"
                aria-label="Step4"
                @click="checkChecklist"
              >
                4️⃣ 验收Checklist
              </button>
            </div>
          </div>
          <div class="director-mode-section">
            <h4>🎬 导演模式</h4>
            <div class="director-input-row">
              <input
                v-model="directorInput"
                class="director-input"
                placeholder="输入方向，AI写细节..."
                @keyup.enter="directorExpand"
              />
              <select v-model="directorType" class="director-type-select">
                <option value="">自动识别</option>
                <option value="action">⚔️ 动作→场景</option>
                <option value="dialogue">💬 对话→交互</option>
                <option value="narration">🌅 叙述→氛围</option>
                <option value="description">🖼️ 描写→画面</option>
              </select>
              <button
                class="btn-gothic btn-small"
                :disabled="!directorInput.trim() || aiLoading"
                aria-label="导演模式扩展"
                @click="directorExpand"
              >
                🎬 扩展
              </button>
            </div>
            <div v-if="directorResult" class="director-result">
              <div class="director-result-header">
                <span class="director-type-badge">{{
                  directorResult.input_type_label
                }}</span>
                <button
                  class="btn-gothic btn-tiny"
                  aria-label="插入"
                  @click="insertDirectorResult"
                >
                  📥 插入编辑器
                </button>
              </div>
              <div class="director-result-text">
                {{ directorResult.expanded_text }}
              </div>
            </div>
          </div>
        </div>

        <div v-if="aiTab === 'context'" class="ai-context-preview">
          <div v-if="contextLoading" class="ref-loading">
            ⏳ 加载上下文预览...
          </div>
          <div v-else-if="contextPreview" class="context-content">
            <div
              v-for="(section, key) in contextPreview"
              :key="key"
              class="context-section"
            >
              <div class="context-header" @click="toggleContextSection(key)">
                <span>{{ contextLabels[key] || key }}</span>
                <span class="toggle-icon">{{
                  expandedSections[key] ? "▼" : "▶"
                }}</span>
              </div>
              <div v-if="expandedSections[key]" class="context-body">
                <pre>{{ section }}</pre>
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">点击"上下文"标签加载预览</div>
        </div>

        <div v-if="aiTab === 'foreshadow'" class="ai-foreshadow">
          <div v-if="foreshadowLoading" class="ref-loading">
            ⏳ 加载伏笔数据...
          </div>
          <div v-else-if="foreshadows.length > 0" class="foreshadow-content">
            <div class="foreshadow-stats">
              <span class="fs-stat"
                >🌱 已种:
                {{
                  foreshadows.filter(
                    (f) => f.status === "planted" || f.status === "active",
                  ).length
                }}</span
              >
              <span class="fs-stat"
                >✅ 已收:
                {{
                  foreshadows.filter((f) => f.status === "resolved").length
                }}</span
              >
              <span class="fs-stat"
                >⚠️ 紧急:
                {{
                  foreshadows.filter((f) => f.urgency === "high").length
                }}</span
              >
            </div>
            <div
              v-for="fs in foreshadows"
              :key="fs.key || fs.id"
              class="foreshadow-card"
              :class="'status-' + fs.status"
            >
              <div class="fs-header">
                <span class="fs-name">{{
                  fs.description?.slice(0, 30) || fs.key || "未命名"
                }}</span>
                <span class="fs-status-badge" :class="'badge-' + fs.status">{{
                  fs.status
                }}</span>
              </div>
              <div class="fs-meta">
                <span v-if="fs.planted_chapter"
                  >🌱 第{{ fs.planted_chapter }}章</span
                >
                <span v-if="fs.target_chapter"
                  >🎯 第{{ fs.target_chapter }}章</span
                >
                <span
                  v-if="fs.urgency"
                  class="fs-urgency"
                  :class="'urgency-' + fs.urgency"
                  >{{ fs.urgency }}</span
                >
              </div>
              <div v-if="fs.description" class="fs-desc">
                {{ fs.description }}
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">暂无伏笔数据</div>
        </div>

        <div v-if="aiTab === 'branch'" class="ai-branch">
          <div v-if="branchLoading" class="ref-loading">⏳ 加载分支数据...</div>
          <div v-else class="branch-content">
            <div v-if="branchChoices.length > 0" class="branch-choices">
              <h4>🔀 本章分支选择</h4>
              <div
                v-for="choice in branchChoices"
                :key="choice.choice_id"
                class="branch-choice-card"
                @click="applyChoice(choice.choice_id)"
              >
                <div class="choice-text">{{ choice.choice_text }}</div>
                <div class="choice-meta">
                  <span class="choice-tone">{{ choice.tone }}</span>
                  <span class="choice-effect">{{
                    choice.immediate_effect
                  }}</span>
                </div>
                <div v-if="choice.hidden_variable_changes" class="choice-vars">
                  <span
                    v-for="(val, key) in choice.hidden_variable_changes"
                    :key="key"
                    class="var-tag"
                    :class="val > 0 ? 'var-up' : 'var-down'"
                  >
                    {{ key }} {{ val > 0 ? "+" : "" }}{{ val }}
                  </span>
                </div>
              </div>
            </div>
            <div v-else-if="currentChapter" class="branch-generate">
              <button
                class="btn-gothic btn-small"
                aria-label="生成分支"
                @click="generateChoices"
              >
                🔀 生成分支选择
              </button>
            </div>
            <div v-if="branchStatus" class="branch-variables">
              <h4>📊 隐藏变量</h4>
              <div
                v-for="(val, key) in branchStatus.hidden_variables"
                :key="key"
                class="var-bar-item"
              >
                <span class="var-label">{{
                  branchStatus.variable_schemas?.[key]?.label || key
                }}</span>
                <div class="var-bar">
                  <div
                    class="var-fill"
                    :style="{ width: Math.max(0, Math.min(100, val)) + '%' }"
                  ></div>
                </div>
                <span class="var-value">{{ val }}</span>
              </div>
              <div
                v-if="
                  branchStatus.recent_choices &&
                  branchStatus.recent_choices.length
                "
                class="recent-choices"
              >
                <h5>最近选择</h5>
                <div
                  v-for="(rc, idx) in branchStatus.recent_choices"
                  :key="idx"
                  class="recent-choice-item"
                >
                  第{{ rc.chapter }}章: {{ rc.choice_text }}
                </div>
              </div>
            </div>
          </div>
        </div>

        <div v-if="aiTab === 'tkg'" class="ai-tkg">
          <div v-if="tkgLoading" class="ref-loading">
            ⏳ 加载时序知识图谱...
          </div>
          <div v-else class="tkg-content">
            <div v-if="tkgStats" class="tkg-stats">
              <h4>🕸️ 时序知识图谱</h4>
              <div class="tkg-stat-grid">
                <div class="tkg-stat-item">
                  <span class="tkg-stat-value">{{
                    tkgStats.total_nodes || 0
                  }}</span>
                  <span class="tkg-stat-label">事件节点</span>
                </div>
                <div class="tkg-stat-item">
                  <span class="tkg-stat-value">{{
                    tkgStats.total_edges || 0
                  }}</span>
                  <span class="tkg-stat-label">关系边</span>
                </div>
              </div>
              <div v-if="tkgStats.type_distribution" class="tkg-type-dist">
                <div
                  v-for="(count, type) in tkgStats.type_distribution"
                  :key="type"
                  class="tkg-type-bar"
                >
                  <span class="tkg-type-label">{{ type }}</span>
                  <div
                    class="tkg-type-fill"
                    :style="{ width: Math.min(100, count * 10) + '%' }"
                  ></div>
                  <span class="tkg-type-count">{{ count }}</span>
                </div>
              </div>
            </div>
            <div v-if="tkgConflicts.length > 0" class="tkg-conflicts">
              <h4>⚠️ 时序冲突 ({{ tkgConflicts.length }})</h4>
              <div
                v-for="(conflict, idx) in tkgConflicts"
                :key="idx"
                class="tkg-conflict-card"
                :class="'severity-' + conflict.severity"
              >
                <div class="conflict-type">{{ conflict.type }}</div>
                <div class="conflict-desc">{{ conflict.description }}</div>
                <div v-if="conflict.suggestion" class="conflict-suggestion">
                  💡 {{ conflict.suggestion }}
                </div>
              </div>
            </div>
            <div v-else-if="!tkgLoading" class="tkg-no-conflicts">
              <p>✅ 未检测到时序冲突</p>
            </div>
            <div class="tkg-actions">
              <button
                class="btn-gothic btn-small"
                aria-label="提取图谱"
                @click="extractTKG"
              >
                🔗 提取本章图谱
              </button>
              <button
                class="btn-gothic btn-small"
                aria-label="刷新图谱"
                @click="loadTKGData"
              >
                🔄 刷新
              </button>
            </div>
          </div>
        </div>

        <div v-if="aiTab === 'quality'" class="ai-quality-report">
          <div v-if="qualityLoading" class="ref-loading">
            ⏳ 加载质量报告...
          </div>
          <div v-else-if="qualityReport" class="quality-content">
            <div class="quality-scores">
              <div class="score-item">
                <span class="score-label">AI感</span>
                <div class="score-bar">
                  <div
                    class="score-fill"
                    :style="{ width: qualityReport.ai_score + '%' }"
                  ></div>
                </div>
                <span class="score-value">{{ qualityReport.ai_score }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">连贯性</span>
                <div class="score-bar">
                  <div
                    class="score-fill"
                    :style="{ width: qualityReport.coherence_score + '%' }"
                  ></div>
                </div>
                <span class="score-value">{{
                  qualityReport.coherence_score
                }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">一致性</span>
                <div class="score-bar">
                  <div
                    class="score-fill"
                    :style="{ width: qualityReport.consistency_score + '%' }"
                  ></div>
                </div>
                <span class="score-value">{{
                  qualityReport.consistency_score
                }}</span>
              </div>
              <div class="score-item">
                <span class="score-label">综合</span>
                <div class="score-bar">
                  <div
                    class="score-fill overall"
                    :style="{ width: qualityReport.overall_score + '%' }"
                  ></div>
                </div>
                <span class="score-value">{{
                  qualityReport.overall_score
                }}</span>
              </div>
            </div>
            <div v-if="qualityReport.readability" class="readability-section">
              <h4>📊 追读力</h4>
              <div class="readability-score">
                {{ qualityReport.readability.readability_score || 0 }}/100
              </div>
              <div class="readability-details">
                <span
                  >钩子:
                  {{
                    (qualityReport.readability.hook_density * 100).toFixed(0)
                  }}%</span
                >
                <span
                  >爽点:
                  {{
                    (
                      qualityReport.readability.cool_point_density * 100
                    ).toFixed(0)
                  }}%</span
                >
                <span
                  >微兑现:
                  {{ qualityReport.readability.micro_payoff_count }}</span
                >
                <span>债务: {{ qualityReport.readability.debt_count }}</span>
              </div>
            </div>
            <div
              v-if="qualityReport.issues && qualityReport.issues.length"
              class="issues-section"
            >
              <h4>⚠️ 问题</h4>
              <div
                v-for="(issue, idx) in qualityReport.issues"
                :key="idx"
                class="issue-item"
              >
                {{ issue }}
              </div>
            </div>
            <div
              v-if="
                qualityReport.detailed_issues &&
                qualityReport.detailed_issues.length
              "
              class="detailed-issues-section"
            >
              <h4>🔍 详细问题</h4>
              <div
                v-for="(di, idx) in qualityReport.detailed_issues"
                :key="idx"
                class="detailed-issue-item"
                :class="'severity-' + di.severity"
              >
                <span class="issue-badge">{{ di.severity }}</span>
                <span class="issue-desc">{{ di.description }}</span>
                <div v-if="di.evidence" class="issue-evidence">
                  证据：{{ di.evidence }}
                </div>
                <div v-if="di.suggestion" class="issue-suggestion">
                  建议：{{ di.suggestion }}
                </div>
              </div>
            </div>
            <div v-if="antiSlopResult" class="anti-slop-section">
              <h4>🧹 AI痕迹检测</h4>
              <div class="slop-score-bar">
                <span>扣分: {{ antiSlopResult.slop_score }}</span>
                <span
                  :class="
                    antiSlopResult.slop_score > 10
                      ? 'score-bad'
                      : antiSlopResult.slop_score > 0
                        ? 'score-ok'
                        : 'score-good'
                  "
                >
                  {{
                    antiSlopResult.slop_score > 10
                      ? "较重"
                      : antiSlopResult.slop_score > 0
                        ? "轻微"
                        : "无"
                  }}
                </span>
              </div>
              <div
                v-for="(issue, idx) in antiSlopResult.issues"
                :key="idx"
                class="detailed-issue-item"
                :class="'severity-' + issue.severity"
              >
                <span class="issue-badge">{{ issue.severity }}</span>
                <span class="issue-desc">{{ issue.description }}</span>
                <div v-if="issue.evidence" class="issue-evidence">
                  {{ issue.evidence }}
                </div>
                <div v-if="issue.suggestion" class="issue-suggestion">
                  建议：{{ issue.suggestion }}
                </div>
              </div>
            </div>
            <div v-if="ruleAuditResult" class="rule-audit-section">
              <h4>📏 规则审查</h4>
              <div
                v-for="(issue, idx) in ruleAuditResult.issues"
                :key="idx"
                class="detailed-issue-item"
                :class="'severity-' + issue.severity"
              >
                <span class="issue-badge">{{ issue.severity }}</span>
                <span class="issue-desc">{{ issue.description }}</span>
                <div v-if="issue.evidence" class="issue-evidence">
                  {{ issue.evidence }}
                </div>
              </div>
            </div>
            <div v-if="aiDetectResult" class="ai-detect-section">
              <h4>🎯 AI检测评分</h4>
              <div class="ai-detect-score-bar">
                <span
                  >AI概率:
                  {{
                    ((aiDetectResult.ai_probability ?? 0) * 100).toFixed(1)
                  }}%</span
                >
                <span
                  :class="
                    (aiDetectResult.ai_probability ?? 0) > 0.7
                      ? 'score-bad'
                      : (aiDetectResult.ai_probability ?? 0) > 0.4
                        ? 'score-ok'
                        : 'score-good'
                  "
                >
                  {{
                    (aiDetectResult.ai_probability ?? 0) > 0.7
                      ? "高风险"
                      : (aiDetectResult.ai_probability ?? 0) > 0.4
                        ? "中等"
                        : "低风险"
                  }}
                </span>
                <span style="font-size: 11px; color: var(--ink-light)"
                  >检测器: {{ aiDetectResult.provider || "内置" }}</span
                >
              </div>
              <div class="ai-detect-prob-bar">
                <div
                  class="ai-detect-fill"
                  :style="{
                    width: (aiDetectResult.ai_probability ?? 0) * 100 + '%',
                  }"
                ></div>
              </div>
              <div v-if="aiDetectResult.is_ai" style="margin-top: 8px">
                <button
                  class="btn-gothic btn-small"
                  :disabled="aiRewriting"
                  style="border-color: #e91e63; font-size: 11px"
                  @click="aiRewriteChapter"
                >
                  {{ aiRewriting ? "⏳ 改写中..." : "🔄 反检测改写" }}
                </button>
              </div>
              <div
                v-if="aiRewriteResult"
                style="margin-top: 8px; font-size: 12px"
              >
                <div
                  v-if="aiRewriteResult.was_rewritten"
                  style="color: var(--jade-light)"
                >
                  ✅ 已改写 | 原AI概率:
                  {{
                    ((aiRewriteResult.original_ai_prob ?? 0) * 100).toFixed(1)
                  }}%
                </div>
                <div v-else style="color: var(--ink-light)">
                  ℹ️ 无需改写，当前文本AI概率已足够低
                </div>
              </div>
            </div>
            <div class="cost-info">
              <div class="cost-header" @click="loadCostReport">
                <span>💰 成本报告</span>
                <span class="toggle-icon">{{ costReport ? "▼" : "▶" }}</span>
              </div>
              <div v-if="costReport" class="cost-body">
                <div class="cost-item">
                  写作模型: {{ costReport.writing_calls }}次
                </div>
                <div class="cost-item">
                  监控模型: {{ costReport.monitoring_calls }}次
                </div>
                <div class="cost-item">
                  总调用: {{ costReport.total_calls }}次
                </div>
                <div v-if="costReport.is_dual_model" class="cost-item">
                  双模型: ✅
                </div>
                <div v-else class="cost-item">双模型: ❌ (未配置监控模型)</div>
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">运行一致性检查后查看质量报告</div>
          <div class="checklist-section">
            <h4>📋 写作Checklist</h4>
            <div class="checklist-actions">
              <button
                class="btn-gothic btn-small"
                aria-label="生成Checklist"
                @click="generateChecklist"
              >
                生成
              </button>
              <button
                class="btn-gothic btn-small"
                aria-label="检查完成度"
                @click="checkChecklist"
              >
                检查
              </button>
            </div>
            <div v-if="writingChecklist.length > 0" class="checklist-items">
              <div
                v-for="(item, idx) in writingChecklist"
                :key="idx"
                class="checklist-item"
                :class="{ 'item-done': item.status === 'completed' }"
              >
                <span class="checklist-checkbox">{{
                  item.status === "completed" ? "✅" : "⬜"
                }}</span>
                <span
                  class="checklist-priority"
                  :class="'priority-' + item.priority"
                  >{{
                    item.priority === "must"
                      ? "★"
                      : item.priority === "should"
                        ? "●"
                        : "○"
                  }}</span
                >
                <span class="checklist-text">{{ item.item }}</span>
                <span class="checklist-cat">{{ item.category_label }}</span>
              </div>
            </div>
            <div v-if="checklistReport" class="checklist-report">
              完成率: {{ checklistReport.rate }}% ({{
                checklistReport.completed
              }}/{{ checklistReport.total }})
              <span
                v-if="!checklistReport.must_completed"
                class="checklist-warning"
                >⚠️ 必选项未全部完成</span
              >
            </div>
          </div>
        </div>

        <div v-if="aiTab === 'reader'" class="ai-reader-sim">
          <div v-if="readerLoading" class="ref-loading">
            ⏳ 模拟读者阅读中...
          </div>
          <div v-else-if="readerResult" class="reader-content">
            <div class="reader-overview">
              <div class="reader-avg-score">
                平均分: {{ readerResult.average_score }}/10
              </div>
              <div class="reader-continue-rate">
                续读率: {{ (readerResult.continue_rate * 100).toFixed(0) }}%
              </div>
            </div>
            <div
              v-if="
                readerResult.top_concerns && readerResult.top_concerns.length
              "
              class="reader-concerns"
            >
              <h4>⚠️ 共性问题</h4>
              <div
                v-for="(c, idx) in readerResult.top_concerns"
                :key="idx"
                class="concern-item"
              >
                {{ c }}
              </div>
            </div>
            <div
              v-for="(profile, key) in readerResult.profiles"
              :key="key"
              class="reader-profile-card"
            >
              <div class="profile-header">
                <span class="profile-name">{{ profile.profile_name }}</span>
                <span
                  class="profile-score"
                  :class="
                    profile.score >= 7
                      ? 'score-good'
                      : profile.score >= 5
                        ? 'score-ok'
                        : 'score-bad'
                  "
                  >{{ profile.score }}/10</span
                >
              </div>
              <div class="profile-continue">
                续读: {{ profile.will_continue }}
              </div>
              <div v-if="profile.favorite_part" class="profile-fav">
                👍 {{ profile.favorite_part.slice(0, 60) }}
              </div>
              <div v-if="profile.least_favorite" class="profile-least">
                👎 {{ profile.least_favorite.slice(0, 60) }}
              </div>
              <div
                v-if="profile.concerns && profile.concerns.length"
                class="profile-concerns"
              >
                <span
                  v-for="(c, i) in profile.concerns.slice(0, 3)"
                  :key="i"
                  class="concern-tag"
                  >{{ c }}</span
                >
              </div>
              <div v-if="profile.one_liner" class="profile-one-liner">
                💬 "{{ profile.one_liner }}"
              </div>
            </div>
          </div>
          <div v-else class="ref-empty">
            <button
              class="btn-gothic btn-small"
              aria-label="模拟读者"
              @click="loadReaderSim"
            >
              🎭 开始模拟
            </button>
          </div>
        </div>

        <div v-if="aiTab === 'publish'" class="ai-publish">
          <h4>📦 出版导出</h4>
          <div class="publish-actions">
            <button
              class="btn-gothic btn-small"
              data-testid="export-epub"
              aria-label="导出ePub"
              @click="exportEpub"
            >
              📖 导出ePub
            </button>
            <button
              class="btn-gothic btn-small"
              data-testid="export-pdf"
              aria-label="导出PDF"
              @click="exportPdf"
            >
              📄 导出PDF
            </button>
            <button
              class="btn-gothic btn-small"
              aria-label="封面Prompt"
              @click="generateCoverPrompt"
            >
              🎨 封面Prompt
            </button>
            <button
              class="btn-gothic btn-small"
              aria-label="有声书脚本"
              @click="generateAudiobookScript"
            >
              🎙️ 有声书脚本
            </button>
          </div>
          <div v-if="publishResult" class="publish-result">
            <div v-if="publishResult.file_path" class="publish-path">
              📁 {{ publishResult.file_path }}
            </div>
            <div v-if="publishResult.cover_prompt" class="cover-prompt">
              <h5>封面Prompt</h5>
              <pre>{{
                typeof publishResult.cover_prompt === "string"
                  ? publishResult.cover_prompt
                  : JSON.stringify(publishResult.cover_prompt, null, 2)
              }}</pre>
            </div>
          </div>
          <div v-if="publishLoading" class="ref-loading">⏳ 处理中...</div>
        </div>

        <div v-if="showOutlineInput" class="ai-outline-input">
          <label>大纲指引（可选）</label>
          <textarea
            v-model="outlineText"
            class="outline-textarea"
            placeholder="输入本章大纲，AI将按大纲方向生成..."
            rows="3"
          ></textarea>
        </div>

        <div class="reference-selector">
          <div
            class="ref-selector-header"
            @click="showRefSelector = !showRefSelector"
          >
            <span>📚 参考风格</span>
            <span class="toggle-icon">{{ showRefSelector ? "▼" : "▶" }}</span>
          </div>
          <div v-if="showRefSelector" class="ref-selector-body">
            <div v-if="refLoading" class="ref-loading">⏳ 加载中...</div>
            <div v-else-if="availableRefs.length === 0" class="ref-empty">
              暂无已分析的参考小说
            </div>
            <div v-else class="ref-list">
              <div
                v-for="ref in availableRefs"
                :key="ref.id"
                class="ref-item"
                :class="{ selected: selectedRefIds.includes(ref.id) }"
                @click="toggleRef(ref.id)"
              >
                <span class="ref-check">{{
                  selectedRefIds.includes(ref.id) ? "✅" : "⬜"
                }}</span>
                <span class="ref-title">{{ ref.title }}</span>
                <span class="ref-genre">{{ ref.plot_types }}</span>
              </div>
            </div>
            <div v-if="selectedRefIds.length > 0" class="ref-selected-info">
              已选 {{ selectedRefIds.length }}/3 本参考
            </div>
          </div>
        </div>

        <div v-if="aiResult" class="ai-result">
          <h4>AI输出：</h4>
          <div class="result-content">{{ aiResult }}</div>
          <div class="ai-result-actions">
            <button
              class="btn-gothic btn-small"
              data-testid="append-ai-result"
              aria-label="追加到编辑器"
              @click="applyAIResult"
            >
              ✅ 追加到编辑器
            </button>
            <button
              class="btn-gothic btn-small"
              data-testid="replace-ai-result"
              aria-label="替换编辑器内容"
              @click="replaceWithAIResult"
            >
              🔄 替换编辑器内容
            </button>
          </div>
        </div>

        <div v-if="aiLoading" class="ai-loading">
          <div class="loading-gothic"></div>
          <p>{{ aiLoadingText }}</p>
          <div v-if="streamProgress > 0" class="stream-progress">
            <div class="progress-bar">
              <div
                class="progress-fill"
                :style="{ width: Math.min(streamProgress / 30, 100) + '%' }"
              ></div>
            </div>
            <span class="progress-text">已生成 {{ streamProgress }} 字</span>
          </div>
        </div>
      </aside>
    </div>

    <div class="mobile-tab-bar">
      <button
        class="mobile-tab"
        :class="{ active: mobileTab === 'editor' }"
        aria-label="编辑"
        @click="mobileTab = 'editor'"
      >
        ✍️ 编辑
      </button>
      <button
        class="mobile-tab"
        :class="{ active: mobileTab === 'chapters' }"
        aria-label="章节"
        @click="mobileTab = 'chapters'"
      >
        📋 章节
      </button>
      <button
        class="mobile-tab"
        :class="{ active: mobileTab === 'ai' }"
        aria-label="AI助手"
        @click="
          mobileTab = 'ai';
          showAIPanel = true;
        "
      >
        🤖 AI
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import axios from "../utils/axios";
import { useChapterStore } from "../stores/chapter";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
import SaveIndicator from "../components/SaveIndicator.vue";

const API_BASE = axios.defaults.baseURL || "/api";

const route = useRoute();
const router = useRouter();
const chapterStore = useChapterStore();
const novelStore = useNovelStore();
const presetStore = usePresetStore();
const { confirm } = useConfirm();

const content = ref("");
const chapterTitle = ref("");
const showAIPanel = ref(false);
const aiTab = ref("actions");
const aiResult = ref("");
const aiLoading = ref(false);
const aiLoadingText = ref("AI思考中...");
const streamProgress = ref(0);
const showOutlineInput = ref(true);
const outlineText = ref("");
const showRefSelector = ref(false);
const availableRefs = ref([]);
const contextPreview = ref(null);
const contextLoading = ref(false);
const expandedSections = ref({});
const qualityReport = ref(null);
const qualityLoading = ref(false);
const readerResult = ref(null);
const readerLoading = ref(false);
const publishResult = ref(null);
const publishLoading = ref(false);
const antiSlopResult = ref(null);
const ruleAuditResult = ref(null);
const aiDetectResult = ref(null);
const aiRewriting = ref(false);
const aiRewriteResult = ref(null);
const costReport = ref(null);
const foreshadows = ref([]);
const foreshadowLoading = ref(false);
const branchChoices = ref([]);
const branchStatus = ref(null);
const branchLoading = ref(false);
const tkgStats = ref(null);
const tkgConflicts = ref([]);
const tkgLoading = ref(false);
const directorInput = ref("");
const directorType = ref("");
const directorResult = ref(null);
const isSpeaking = ref(false);
const speechRate = ref(1.0);
const moodImageUrl = ref("");
const writingChecklist = ref([]);
const checklistReport = ref(null);
const contextLabels = {
  foreshadowing_reminder: "🎯 伏笔提醒",
  characters_info: "👤 角色信息",
  compact_memory: "🧠 紧凑记忆",
  resource_constraints: "📦 资源约束",
  emotional_direction: "💫 情感方向",
  main_promise_check: "📜 主线承诺",
  world_setting_enhanced: "🌍 世界设定",
  lorebook_injection: "📖 知识注入",
  previous_summary: "📖 前文摘要",
};
const selectedRefIds = ref([]);
const refLoading = ref(false);
const saveStatus = ref("saved");
const mobileTab = ref("editor");
const dragIndex = ref(-1);
const dragOverIndex = ref(-1);

let autoSaveTimer = null;
let streamAbortController = null;
let skipAutoSave = false;
let loadVersion = 0;

const saveStatusText = computed(() => {
  const map = {
    saved: "✅ 已保存",
    saving: "💾 保存中...",
    unsaved: "● 未保存",
  };
  return map[saveStatus.value] || "";
});

const saveIndicatorStatus = computed(() => {
  if (saveStatus.value === "unsaved") return "unsaved";
  return saveStatus.value;
});

const novelId = ref("");
const currentChapterId = ref("");
const currentChapter = ref(null);
const chapterList = ref([]);

const paragraphs = computed(() => {
  return content.value.split("\n").filter((p) => p.trim()).length;
});

async function loadEditorData() {
  loadVersion++;
  const myVersion = loadVersion;
  novelId.value = route.query.novel_id || "";
  currentChapterId.value = route.query.chapter_id || "";

  if (!novelId.value) return;

  try {
    if (
      !novelStore.currentNovel ||
      novelStore.currentNovel.id !== novelId.value
    ) {
      await novelStore.fetchNovelById(novelId.value);
    }

    if (myVersion !== loadVersion) return;

    const chapters = await chapterStore.fetchChapters(novelId.value);
    if (myVersion !== loadVersion) return;

    chapterList.value = chapters;

    if (currentChapterId.value) {
      await loadChapterContent(currentChapterId.value, myVersion);
    } else if (chapters.length > 0) {
      await loadChapterContent(chapters[0].id, myVersion);
    }
  } catch (error) {
    if (myVersion !== loadVersion) return;
    console.error("加载章节数据失败:", error);
    showToast("加载章节数据失败", "error");
  }

  loadAvailableRefs();
}

async function loadAvailableRefs() {
  refLoading.value = true;
  try {
    const genre = novelStore.currentNovel?.genre || "";
    const res = await axios.post("/references/smart-search", {
      query: genre,
      limit: 20,
    });
    const refs = res.data.data || [];
    availableRefs.value = refs.filter((r) => {
      if (!r.style_notes) return false;
      try {
        const parsed = JSON.parse(r.style_notes);
        return !!(
          parsed.language_style ||
          parsed.rhythm ||
          parsed.plot_patterns
        );
      } catch {
        return false;
      }
    });
  } catch (e) {
    console.error("加载参考库失败:", e);
    showToast("加载参考库失败", "warning");
    availableRefs.value = [];
  } finally {
    refLoading.value = false;
  }
}

function toggleRef(refId) {
  const idx = selectedRefIds.value.indexOf(refId);
  if (idx >= 0) {
    selectedRefIds.value.splice(idx, 1);
  } else if (selectedRefIds.value.length < 3) {
    selectedRefIds.value.push(refId);
  } else {
    showToast("最多选择3本参考小说", "warning");
  }
}

async function loadChapterContent(chapterId, version) {
  skipAutoSave = true;
  try {
    const ch = await chapterStore.fetchChapterDetail(chapterId);
    if (version !== undefined && version !== loadVersion) return;
    currentChapter.value = ch;
    currentChapterId.value = ch.id;
    chapterTitle.value = ch.title || "";
    content.value = ch.content || "";
    saveStatus.value = "saved";
  } catch (error) {
    if (version !== undefined && version !== loadVersion) return;
    console.error("加载章节内容失败:", error);
    showToast("加载章节内容失败", "error");
  } finally {
    setTimeout(() => {
      skipAutoSave = false;
    }, 500);
  }
}

async function switchChapter(ch) {
  if (saveStatus.value === "unsaved") {
    const ok = await confirm("当前章节有未保存的更改，确定要切换吗？", {
      title: "切换章节",
      type: "warning",
    });
    if (!ok) {
      return;
    }
  }
  router.replace({
    path: "/editor",
    query: { novel_id: novelId.value, chapter_id: ch.id },
  });
  resetAIPanelState();
  loadChapterContent(ch.id);
  loadOutlineForChapter(ch.chapter_number);
}

function resetAIPanelState() {
  aiResult.value = "";
  qualityReport.value = null;
  readerResult.value = null;
  antiSlopResult.value = null;
  ruleAuditResult.value = null;
  aiDetectResult.value = null;
  aiRewriteResult.value = null;
  directorResult.value = null;
  branchChoices.value = [];
  writingChecklist.value = [];
  checklistReport.value = null;
  foreshadows.value = [];
  tkgStats.value = null;
  tkgConflicts.value = [];
  contextPreview.value = null;
  expandedSections.value = {};
}

async function loadOutlineForChapter(chapterNumber) {
  if (!novelId.value || !chapterNumber) {
    outlineText.value = "";
    return;
  }
  try {
    const res = await axios.get(`/chapters/outlines/${novelId.value}`);
    if (res.data?.success && res.data.data) {
      const found = res.data.data.find(
        (o) => o.chapter_number === chapterNumber,
      );
      outlineText.value = found?.outline || "";
    }
  } catch (error) {
    outlineText.value = "";
  }
}

function handleEditorKeydown(e) {
  if (e.key === "Tab") {
    e.preventDefault();
    const ta = e.target;
    const start = ta.selectionStart;
    const end = ta.selectionEnd;
    const inserted = "    ";
    content.value =
      content.value.substring(0, start) +
      inserted +
      content.value.substring(end);
    setTimeout(() => {
      ta.selectionStart = ta.selectionEnd = start + inserted.length;
    }, 0);
  }
}

async function saveContent() {
  if (!currentChapterId.value) {
    showToast("没有正在编辑的章节", "warning");
    return;
  }

  saveStatus.value = "saving";
  try {
    await chapterStore.updateChapter(currentChapterId.value, {
      title: chapterTitle.value,
      content: content.value,
      word_count: content.value.length,
    });
    saveStatus.value = "saved";

    const idx = chapterList.value.findIndex(
      (c) => c.id === currentChapterId.value,
    );
    if (idx !== -1) {
      chapterList.value[idx].title = chapterTitle.value;
      chapterList.value[idx].word_count = content.value.length;
    }
  } catch (error) {
    console.error("保存失败:", error);
    saveStatus.value = "unsaved";
    showToast("保存失败", "error");
  }
}

async function createNewChapter() {
  if (!novelId.value) {
    showToast("未指定小说", "warning");
    return;
  }

  const nextNum = chapterList.value.length + 1;
  const title = `第${nextNum}章`;

  try {
    const newCh = await chapterStore.createChapter({
      novel_id: novelId.value,
      chapter_number: nextNum,
      title: title,
      content: "",
      word_count: 0,
    });
    const chapterData = newCh.data || newCh;
    const newChapter = {
      id: chapterData.chapter_id || chapterData.id,
      chapter_number: nextNum,
      title: title,
      novel_id: novelId.value,
      word_count: 0,
    };
    chapterList.value.push(newChapter);
    switchChapter(newChapter);
    showToast("新章节已创建", "success");
  } catch (error) {
    console.error("创建章节失败:", error);
    showToast("创建章节失败", "error");
  }
}

function goBack() {
  if (novelId.value) {
    router.push(`/novels/${novelId.value}`);
  } else {
    router.push("/novels");
  }
}

async function generateChapter() {
  if (!novelId.value) {
    showToast("未指定小说", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const genre = novelStore.currentNovel?.genre || "";
    let worldSetting = "";
    try {
      const wsData = await presetStore.fetchWorldSettings(genre);
      worldSetting = wsData.template || "";
    } catch (e) {
      showToast("世界观预设加载失败，将使用默认设置", "info");
    }

    const res = await axios.post("/ai/generate-chapter", {
      novel_id: novelId.value,
      chapter_title:
        chapterTitle.value || `第${chapterList.value.length + 1}章`,
      chapter_number: currentChapter.value
        ? currentChapter.value.chapter_number
        : chapterList.value.length + 1,
      outline: outlineText.value || "",
      previous_chapter: content.value ? content.value.slice(-2000) : "",
      genre: genre,
      world_setting: worldSetting,
      characters_info: "",
      reference_ids:
        selectedRefIds.value.length > 0 ? selectedRefIds.value : undefined,
    });
    aiResult.value = res.data.data?.content || res.data.content || "";
    showToast("章节生成成功！", "success");
  } catch (error) {
    console.error("生成失败:", error);
    showToast("生成失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function suggestContinuation() {
  if (!content.value) {
    showToast("请先输入一些内容", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const res = await axios.post("/ai/suggest-continuation", {
      text: content.value,
      style: "continue",
    });
    aiResult.value = res.data.data?.suggestion || res.data.suggestion || "";
    showToast("续写建议已生成", "success");
  } catch (error) {
    showToast("生成失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function checkConsistency() {
  if (!content.value) {
    showToast("请先输入内容", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const res = await axios.post("/ai/check-consistency", {
      chapter_content: content.value,
    });
    aiResult.value = res.data.data?.issues || res.data.issues || "";
    if (res.data.data?.quality || res.data.quality) {
      qualityReport.value = res.data.data?.quality || res.data.quality;
    }
    showToast("一致性检查完成", "success");
  } catch (error) {
    showToast("检查失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function loadContextPreview() {
  if (!novelId.value) return;
  contextLoading.value = true;
  try {
    const res = await axios.get(`/novels/${novelId.value}/context-preview`);
    if (res.data && res.data.data && typeof res.data.data === "object") {
      const filtered = {};
      for (const [key, value] of Object.entries(res.data.data)) {
        if (value && typeof value === "string" && value.trim()) {
          filtered[key] = value;
        }
      }
      contextPreview.value = Object.keys(filtered).length > 0 ? filtered : null;
    } else if (res.data && typeof res.data === "object" && !res.data.data) {
      const filtered = {};
      for (const [key, value] of Object.entries(res.data)) {
        if (
          value &&
          typeof value === "string" &&
          value.trim() &&
          key !== "success"
        ) {
          filtered[key] = value;
        }
      }
      contextPreview.value = Object.keys(filtered).length > 0 ? filtered : null;
    }
  } catch (e) {
    console.error("加载上下文预览失败:", e);
    showToast("加载上下文预览失败", "warning");
    contextPreview.value = null;
  } finally {
    contextLoading.value = false;
  }
}

async function loadQualityReport() {
  if (!novelId.value || !currentChapter.value) return;
  try {
    const chNum = currentChapter.value.chapter_number;
    const [slopRes, auditRes] = await Promise.allSettled([
      axios.post(`/novels/${novelId.value}/anti-slop/${chNum}`),
      axios.post(`/novels/${novelId.value}/rule-audit/${chNum}`),
    ]);
    const slopData =
      slopRes.status === "fulfilled" && slopRes.value
        ? slopRes.value.data?.data
        : null;
    const auditData =
      auditRes.status === "fulfilled" && auditRes.value
        ? auditRes.value.data?.data
        : null;

    const slopScore = slopData?.slop_score ?? 0;
    const auditIssues = auditData?.issues ?? [];
    const overallScore = Math.max(
      0,
      Math.round(100 - slopScore * 10 - auditIssues.length * 3),
    );

    qualityReport.value = {
      ai_score: Math.round(slopScore * 10),
      coherence_score: Math.max(
        0,
        100 -
          auditIssues.filter((i) => (i.type || i) === "coherence").length * 15,
      ),
      consistency_score: Math.max(
        0,
        100 -
          auditIssues.filter((i) => (i.type || i) === "consistency").length *
            15,
      ),
      overall_score: overallScore,
      slop: slopData,
      audit: auditData,
      issues: auditIssues.map((i) =>
        typeof i === "string"
          ? i
          : i.message || i.description || JSON.stringify(i),
      ),
      readability: null,
    };
  } catch (error) {
    showToast("加载质量报告失败", "warning");
  }
}

async function loadReaderSim() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  readerLoading.value = true;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(
      `/novels/${novelId.value}/reader-simulation/${chNum}`,
    );
    readerResult.value = res.data.data || null;
    showToast("读者模拟完成", "success");
  } catch (error) {
    showToast("读者模拟失败", "error");
  } finally {
    readerLoading.value = false;
  }
}

async function exportEpub() {
  if (!novelId.value) return;
  publishLoading.value = true;
  try {
    const res = await axios.post(`/novels/${novelId.value}/export-epub`);
    publishResult.value = res.data.data || {};
    showToast("ePub导出成功", "success");
  } catch (error) {
    showToast("ePub导出失败", "error");
  } finally {
    publishLoading.value = false;
  }
}

async function exportPdf() {
  if (!novelId.value) return;
  publishLoading.value = true;
  try {
    const res = await axios.post(`/novels/${novelId.value}/export-pdf`);
    publishResult.value = res.data.data || {};
    showToast("PDF导出成功", "success");
  } catch (error) {
    showToast("PDF导出失败", "error");
  } finally {
    publishLoading.value = false;
  }
}

async function generateCoverPrompt() {
  if (!novelId.value) return;
  publishLoading.value = true;
  try {
    const res = await axios.post(
      `/novels/${novelId.value}/generate-cover-prompt`,
    );
    publishResult.value = res.data.data || {};
    showToast("封面Prompt生成成功", "success");
  } catch (error) {
    showToast("封面Prompt生成失败", "error");
  } finally {
    publishLoading.value = false;
  }
}

async function generateAudiobookScript() {
  if (!novelId.value) return;
  publishLoading.value = true;
  try {
    const res = await axios.post(
      `/novels/${novelId.value}/generate-audiobook-script`,
    );
    publishResult.value = res.data.data || {};
    showToast("有声书脚本生成成功", "success");
  } catch (error) {
    showToast("有声书脚本生成失败", "error");
  } finally {
    publishLoading.value = false;
  }
}

async function antiSlopCheck() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  aiLoading.value = true;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(`/novels/${novelId.value}/anti-slop/${chNum}`);
    antiSlopResult.value = res.data.data || null;
    aiTab.value = "quality";
    showToast(
      `AI痕迹检测完成，扣分${antiSlopResult.value?.slop_score || 0}`,
      "success",
    );
  } catch (error) {
    showToast("AI痕迹检测失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function ruleAuditCheck() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  aiLoading.value = true;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(
      `/novels/${novelId.value}/rule-audit/${chNum}`,
    );
    ruleAuditResult.value = res.data.data || null;
    aiTab.value = "quality";
    const critical = (ruleAuditResult.value?.issues || []).filter(
      (i) => i.severity === "critical",
    ).length;
    showToast(
      `规则审查完成，${critical}个严重问题`,
      critical > 0 ? "warning" : "success",
    );
  } catch (error) {
    showToast("规则审查失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function aiDetectChapter() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  aiLoading.value = true;
  aiDetectResult.value = null;
  aiRewriteResult.value = null;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.get(`/detection/chapter/${novelId.value}/${chNum}`);
    const detectData = res.data.data || res.data || {};
    aiDetectResult.value = detectData;
    aiTab.value = "quality";
    const prob = ((detectData.ai_probability || 0) * 100).toFixed(1);
    showToast(
      `AI检测完成，AI概率 ${prob}%`,
      detectData.is_ai ? "warning" : "success",
    );
  } catch (error) {
    showToast(
      "AI检测失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    aiLoading.value = false;
  }
}

async function aiRewriteChapter() {
  if (!novelId.value || !currentChapter.value) return;
  const ok = await confirm("反检测改写将修改当前章节内容，确定继续吗？", {
    title: "反检测改写",
    type: "warning",
  });
  if (!ok) return;
  aiRewriting.value = true;
  aiRewriteResult.value = null;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(
      `/detection/chapter/${novelId.value}/${chNum}/rewrite?target_ai_prob=0.3`,
    );
    const rewriteData = res.data.data || res.data;
    aiRewriteResult.value = rewriteData;
    if (rewriteData.was_rewritten) {
      showToast("反检测改写完成，内容已更新", "success");
      const chRes = await axios.get("/chapters/", {
        params: { novel_id: novelId.value },
      });
      const chapters = chRes.data?.data || chRes.data || [];
      const updated = chapters.find((c) => c.chapter_number === chNum);
      if (updated) {
        content.value = updated.content || content.value;
      }
    } else {
      showToast("无需改写，当前文本AI概率已足够低", "info");
    }
  } catch (error) {
    showToast(
      "反检测改写失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    aiRewriting.value = false;
  }
}

async function loadCostReport() {
  if (costReport.value) {
    costReport.value = null;
    return;
  }
  try {
    const res = await axios.get("/novels/cost-report");
    costReport.value = res.data.data || null;
  } catch (e) {
    console.error("加载成本报告失败:", e);
    costReport.value = null;
    showToast("加载成本报告失败", "warning");
  }
}

async function loadForeshadows() {
  if (!novelId.value) return;
  foreshadowLoading.value = true;
  try {
    const res = await axios.get(`/chapters/foreshadows/${novelId.value}`);
    const data = res.data.data || res.data;
    foreshadows.value = Array.isArray(data)
      ? data
      : data.hooks || data.foreshadows || [];
  } catch (e) {
    console.error("加载伏笔数据失败:", e);
    foreshadows.value = [];
    showToast("加载伏笔数据失败", "warning");
  } finally {
    foreshadowLoading.value = false;
  }
}

async function loadBranchStatus() {
  if (!novelId.value) return;
  branchLoading.value = true;
  try {
    const res = await axios.get(`/novels/${novelId.value}/branch-status`);
    branchStatus.value = res.data.data || null;
  } catch (e) {
    console.error("加载分支状态失败:", e);
    branchStatus.value = null;
    showToast("加载分支状态失败", "warning");
  } finally {
    branchLoading.value = false;
  }
}

async function generateChoices() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  branchLoading.value = true;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(
      `/novels/${novelId.value}/generate-choices/${chNum}`,
    );
    branchChoices.value = (res.data.data || res.data)?.choices || [];
    showToast(`生成了${branchChoices.value.length}个分支选择`, "success");
  } catch (e) {
    console.error("分支生成失败:", e);
    showToast("分支生成失败", "error");
  } finally {
    branchLoading.value = false;
  }
}

async function applyChoice(choiceId) {
  if (!novelId.value || !currentChapter.value) return;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post(
      `/novels/${novelId.value}/apply-choice/${chNum}`,
      { choice_id: choiceId },
    );
    if (res.data.success) {
      showToast("选择已应用", "success");
      branchChoices.value = [];
      await loadBranchStatus();
    }
  } catch (e) {
    console.error("选择应用失败:", e);
    showToast("选择应用失败", "error");
  }
}

async function loadTKGData() {
  if (!novelId.value) return;
  tkgLoading.value = true;
  try {
    const [statsRes, conflictsRes] = await Promise.all([
      axios.get(`/generator/tkg/statistics/${novelId.value}`),
      axios.get(`/generator/tkg/conflicts/${novelId.value}`),
    ]);
    tkgStats.value = statsRes.data.data || null;
    tkgConflicts.value =
      (conflictsRes.data.data || conflictsRes.data)?.conflicts || [];
  } catch (e) {
    console.error("加载TKG数据失败:", e);
    tkgStats.value = null;
    tkgConflicts.value = [];
    showToast("加载知识图谱失败", "warning");
  } finally {
    tkgLoading.value = false;
  }
}

async function extractTKG() {
  if (!novelId.value || !currentChapter.value) {
    showToast("请先选择章节", "warning");
    return;
  }
  tkgLoading.value = true;
  try {
    const chNum = currentChapter.value.chapter_number;
    const res = await axios.post("/generator/tkg/extract", {
      novel_id: novelId.value,
      chapter_number: chNum,
    });
    if (res.data.success) {
      const added = (res.data.data || res.data)?.added || 0;
      showToast(`提取完成，新增${added}条关系`, "success");
      await loadTKGData();
    }
  } catch (e) {
    console.error("图谱提取失败:", e);
    showToast("图谱提取失败", "error");
  } finally {
    tkgLoading.value = false;
  }
}

function toggleContextSection(key) {
  expandedSections.value[key] = !expandedSections.value[key];
}

async function directorExpand() {
  if (!directorInput.value.trim()) return;
  aiLoading.value = true;
  directorResult.value = null;
  try {
    const payload = {
      user_input: directorInput.value.trim(),
      input_type: directorType.value || null,
    };
    if (novelId.value) {
      payload.novel_id = novelId.value;
      payload.chapter_number = currentChapter.value?.chapter_number || 0;
    }
    const res = await axios.post("/generator/director/expand", payload);
    if (res.data.success) {
      directorResult.value = res.data.data || res.data;
      showToast("导演模式扩展完成", "success");
    }
  } catch (e) {
    console.error("导演模式扩展失败:", e);
    showToast("导演模式扩展失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

function insertDirectorResult() {
  if (!directorResult.value?.expanded_text) return;
  const text = directorResult.value.expanded_text;
  if (content.value) {
    content.value += "\n\n" + text;
  } else {
    content.value = text;
  }
  showToast("已插入编辑器", "success");
}

function toggleSpeech() {
  if (!window.speechSynthesis) {
    showToast("浏览器不支持语音合成", "warning");
    return;
  }
  if (isSpeaking.value) {
    window.speechSynthesis.cancel();
    isSpeaking.value = false;
    return;
  }
  if (!content.value || !content.value.trim()) {
    showToast("没有可朗读的内容", "warning");
    return;
  }
  const text = content.value.trim();
  const paragraphs = text.split(/\n+/).filter((p) => p.trim());
  let currentIndex = 0;

  function speakNext() {
    if (currentIndex >= paragraphs.length) {
      isSpeaking.value = false;
      return;
    }
    const utterance = new SpeechSynthesisUtterance(paragraphs[currentIndex]);
    utterance.lang = "zh-CN";
    utterance.rate = speechRate.value;
    utterance.pitch = 1.0;

    const voices = window.speechSynthesis.getVoices();
    if (voices.length === 0) {
      window.speechSynthesis.onvoiceschanged = () => {
        const v = window.speechSynthesis.getVoices();
        const zhV = v.find((voice) => voice.lang.startsWith("zh"));
        if (zhV) utterance.voice = zhV;
        window.speechSynthesis.speak(utterance);
      };
      return;
    }
    const zhVoice = voices.find((v) => v.lang.startsWith("zh"));
    if (zhVoice) {
      utterance.voice = zhVoice;
    }

    utterance.onend = () => {
      currentIndex++;
      speakNext();
    };
    utterance.onerror = () => {
      isSpeaking.value = false;
      showToast("语音朗读出错", "warning");
    };

    window.speechSynthesis.speak(utterance);
  }

  isSpeaking.value = true;
  speakNext();
}

function generateMoodImage() {
  if (!content.value || content.value.trim().length < 50) {
    showToast("内容太少，无法生成氛围配图", "warning");
    return;
  }

  const text = content.value.trim();
  let seed = 0;
  for (let i = 0; i < text.length; i++) {
    seed = ((seed << 5) - seed + text.charCodeAt(i)) | 0;
  }
  seed = Math.abs(seed);

  const moodKeywords = {
    dark: ["黑暗", "阴影", "夜晚", "深渊", "恐惧", "死亡", "血", "魔"],
    nature: ["森林", "山", "河", "湖", "海", "花", "草", "树", "风", "雨"],
    fire: ["火", "战", "剑", "血", "怒", "烈", "焰", "爆"],
    calm: ["宁静", "平静", "月光", "星辰", "清晨", "安详", "温柔"],
    city: ["城", "街", "楼", "市", "铺", "门", "墙"],
  };

  let moodSeed = seed;
  for (const [mood, keywords] of Object.entries(moodKeywords)) {
    if (keywords.some((kw) => text.includes(kw))) {
      moodSeed = seed + Object.keys(moodKeywords).indexOf(mood) * 1000;
      break;
    }
  }

  const chNum = currentChapter.value?.chapter_number || 1;
  const finalSeed = moodSeed + chNum * 7;

  moodImageUrl.value = `https://picsum.photos/seed/${finalSeed}/800/400`;
  showToast("氛围配图已生成", "success");
}

async function generateChecklist() {
  if (!novelId.value) {
    showToast("请先选择小说", "warning");
    return;
  }
  try {
    const chNum = currentChapter.value?.chapter_number || 1;
    const res = await axios.post("/generator/checklist/generate", {
      novel_id: novelId.value,
      chapter_number: chNum,
    });
    if (res.data.success) {
      writingChecklist.value = (res.data.data || res.data).checklist || [];
      checklistReport.value = null;
      showToast(`生成了${writingChecklist.value.length}条检查项`, "success");
    }
  } catch (e) {
    console.error("Checklist生成失败:", e);
    showToast("Checklist生成失败", "error");
  }
}

async function checkChecklist() {
  if (!novelId.value) {
    showToast("请先选择小说", "warning");
    return;
  }
  try {
    const chNum = currentChapter.value?.chapter_number || 1;
    const res = await axios.post("/generator/checklist/check", {
      novel_id: novelId.value,
      chapter_number: chNum,
      checklist:
        writingChecklist.value.length > 0 ? writingChecklist.value : null,
    });
    if (res.data.success) {
      const checkData = res.data.data || res.data;
      writingChecklist.value = checkData.checklist || [];
      checklistReport.value = checkData.report || null;
      showToast("Checklist检查完成", "success");
    }
  } catch (e) {
    console.error("Checklist检查失败:", e);
    showToast("Checklist检查失败", "error");
  }
}

async function summarizeText() {
  if (!content.value) {
    showToast("请先输入内容", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const res = await axios.post("/ai/summarize", {
      text: content.value,
      summary_type: "plot",
    });
    aiResult.value = res.data.data?.summary || res.data.summary || "";
    showToast("总结生成成功", "success");
  } catch (error) {
    showToast("总结失败", "error");
  } finally {
    aiLoading.value = false;
  }
}

async function expandSelection(expandType) {
  const textarea = document.querySelector(".editor-textarea");
  const selectedText = textarea
    ? textarea.value.substring(textarea.selectionStart, textarea.selectionEnd)
    : "";

  if (!selectedText.trim()) {
    showToast("请先在编辑器中选中要扩写的文本", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const res = await axios.post("/chapters/ai-expand", {
      novel_id: novelId.value,
      selected_text: selectedText,
      expand_type: expandType,
    });
    const data = res.data.data || res.data;
    aiResult.value = data.expanded_text || "";
    showToast(
      `扩写成功（${data.original_length}→${data.expanded_length}字）`,
      "success",
    );
  } catch (error) {
    showToast(
      "扩写失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    aiLoading.value = false;
  }
}

async function selfCheckChapter() {
  if (!content.value.trim()) {
    showToast("请先输入章节内容", "warning");
    return;
  }

  aiLoading.value = true;
  try {
    const res = await axios.post("/ai/self-check", {
      content: content.value,
      chapter_num: currentChapter.value?.chapter_number || 1,
      genre: novelStore.currentNovel?.genre || "",
      novel_id: novelId.value,
      chapter_id: currentChapterId.value,
      auto_save: true,
    });
    const data = res.data.data || res.data;
    const checkResult = data.check_result || "";
    const overall = data.verdict || "";
    const rating = data.overall_rating || "";

    let resultText = `🩺 章节自检结果\n`;
    if (overall)
      resultText += `综合判定：${overall === "PASS" ? "✅ 通过" : overall === "PARTIAL" ? "⚠️ 部分通过" : "❌ 未通过"}\n`;
    if (rating) resultText += `评分：${rating}\n\n`;
    resultText += checkResult;

    aiResult.value = resultText;
    showToast(data.saved ? "自检完成并已保存" : "自检完成", "success");
  } catch (error) {
    showToast(
      "自检失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    aiLoading.value = false;
  }
}

function applyAIResult() {
  content.value += "\n\n" + aiResult.value;
  aiResult.value = "";
  showToast("已追加到编辑器", "success");
}

async function replaceWithAIResult() {
  const ok = await confirm(
    "确定要用AI结果替换编辑器全部内容吗？此操作不可撤销！",
    { title: "替换内容", type: "danger" },
  );
  if (!ok) return;
  content.value = aiResult.value;
  aiResult.value = "";
  showToast("已替换编辑器内容", "success");
}

async function aiContinueStream() {
  if (!novelId.value) {
    showToast("未指定小说", "warning");
    return;
  }
  if (!content.value) {
    showToast("请先输入一些内容作为续写起点", "warning");
    return;
  }

  aiLoading.value = true;
  aiLoadingText.value = "AI正在续写...";
  aiResult.value = "";
  streamProgress.value = 0;
  if (streamAbortController) streamAbortController.abort();
  streamAbortController = new AbortController();

  try {
    const authToken = localStorage.getItem("auth_token") || "";
    const headers = { "Content-Type": "application/json" };
    if (authToken) {
      headers["Authorization"] = `Bearer ${authToken}`;
    }
    const response = await fetch(`${API_BASE}/chapters/ai-continue`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        novel_id: novelId.value,
        current_content: content.value,
        continue_length: 3000,
        style_hint: "",
        outline: outlineText.value,
        stream: true,
      }),
      signal: streamAbortController.signal,
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        let data;
        try {
          data = JSON.parse(line.slice(6));
        } catch {
          continue;
        }

        if (data.error) {
          throw new Error(data.error);
        }
        if (data.done) {
          aiLoadingText.value = `续写完成！共 ${data.length} 字`;
          break;
        }
        if (data.content) {
          aiResult.value += data.content;
          streamProgress.value = data.length;
        }
      }
    }

    showToast(`流式续写完成，共 ${streamProgress.value} 字`, "success");
  } catch (error) {
    console.error("流式续写失败:", error);
    showToast("流式续写失败: " + error.message, "error");
  } finally {
    aiLoading.value = false;
    streamProgress.value = 0;
  }
}

watch(
  () => route.query,
  (newVal, oldVal) => {
    if (newVal.novel_id && newVal.novel_id !== oldVal.novel_id) {
      loadEditorData();
    } else if (newVal.chapter_id && newVal.chapter_id !== oldVal.chapter_id) {
      loadEditorData();
    }
  },
);

watch([content, chapterTitle], () => {
  if (!currentChapterId.value) return;
  if (skipAutoSave) return;
  saveStatus.value = "unsaved";
  if (autoSaveTimer) clearTimeout(autoSaveTimer);
  autoSaveTimer = setTimeout(() => {
    saveContent();
  }, 3000);
});

onMounted(() => {
  loadEditorData();
  window.addEventListener("keydown", handleKeydown);
});

onUnmounted(() => {
  window.removeEventListener("keydown", handleKeydown);
  if (autoSaveTimer) clearTimeout(autoSaveTimer);
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
    window.speechSynthesis.onvoiceschanged = null;
  }
  if (streamAbortController) streamAbortController.abort();
});

function handleKeydown(e) {
  if (e.ctrlKey || e.metaKey) {
    if (e.key === "s") {
      e.preventDefault();
      saveContent();
    } else if (e.key === "Enter" && e.shiftKey) {
      e.preventDefault();
      suggestContinuation();
    }
  }
}

function onDragStart(e, index) {
  dragIndex.value = index;
  e.dataTransfer.effectAllowed = "move";
}

function onDragOver(e, index) {
  e.dataTransfer.dropEffect = "move";
  dragOverIndex.value = index;
}

function onDragLeave() {
  dragOverIndex.value = -1;
}

function onDrop(e, index) {
  e.preventDefault();
  const from = dragIndex.value;
  const to = index;
  if (from === to || from < 0) {
    dragIndex.value = -1;
    dragOverIndex.value = -1;
    return;
  }

  const item = chapterList.value.splice(from, 1)[0];
  chapterList.value.splice(to, 0, item);

  chapterList.value.forEach((ch, i) => {
    ch.chapter_number = i + 1;
  });

  dragIndex.value = -1;
  dragOverIndex.value = -1;
  saveChapterOrder();
}

function onDragEnd() {
  dragIndex.value = -1;
  dragOverIndex.value = -1;
}

async function saveChapterOrder() {
  try {
    const orders = chapterList.value.map((ch, i) => ({
      id: ch.id,
      chapter_number: i + 1,
    }));
    await axios.put("/chapters/reorder", { orders }, { silent: true });
  } catch (e) {
    console.error("章节排序保存失败:", e);
    showToast("章节排序保存失败", "warning");
  }
}
</script>

<style scoped>
.editor-page {
  animation: fadeIn 0.6s ease-in;
}

.editor-topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding: 12px 16px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 8px;
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.topbar-left h2 {
  margin: 0;
  font-size: 18px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.word-count {
  color: var(--ink-light);
  font-size: 13px;
}

.save-status {
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 4px;
  transition: all 0.3s;
}

.save-status.saved {
  color: var(--jade-light);
  opacity: 0.7;
}

.save-status.saving {
  color: var(--gold-accent);
  animation: pulse 1s ease-in-out infinite;
}

.save-status.unsaved {
  color: var(--cinnabar-light);
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.6;
  }
  50% {
    opacity: 1;
  }
}

.editor-layout {
  display: grid;
  grid-template-columns: 220px 1fr 320px;
  gap: 16px;
  min-height: 700px;
}

.outline-panel {
  height: fit-content;
  max-height: 80vh;
  overflow-y: auto;
  padding: 16px;
}

.outline-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 12px;
  font-size: 15px;
  letter-spacing: 1px;
}

.empty-chapters {
  text-align: center;
  padding: 20px;
  color: var(--ink-medium);
  font-size: 13px;
}

.chapter-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chapter-nav-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--bg-tertiary);
  border-left: 3px solid var(--border-gold);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 13px;
}

.chapter-nav-item:hover {
  background: var(--bg-secondary);
  border-left-color: var(--gold-accent);
  transform: translateX(3px);
}

.chapter-nav-item.active {
  border-left-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.1);
}

.chapter-nav-item.dragging {
  opacity: 0.4;
  transform: scale(0.95);
}

.chapter-nav-item.drag-over {
  border-top: 2px solid var(--gold-accent);
}

.ch-drag {
  color: var(--ink-medium);
  font-size: 12px;
  cursor: grab;
  flex-shrink: 0;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.chapter-nav-item:hover .ch-drag {
  opacity: 1;
}

.ch-num {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.ch-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--paper-white);
}

.ch-words {
  color: var(--ink-light);
  font-size: 11px;
  flex-shrink: 0;
}

.editor-main {
  min-width: 0;
}

.editor-container {
  min-height: 700px;
  display: flex;
  flex-direction: column;
  padding: 16px;
}

.chapter-title-input {
  margin-bottom: 12px;
}

.title-input {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 6px;
  color: var(--paper-white);
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 1px;
}

.title-input:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.editor-textarea {
  flex: 1;
  width: 100%;
  min-height: 500px;
  background: var(--bg-secondary);
  border: 2px solid var(--border-gold);
  border-radius: 6px;
  padding: 20px;
  color: var(--paper-white);
  font-family: var(--font-primary);
  font-size: 16px;
  line-height: 1.8;
  resize: none;
}

.editor-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 15px rgba(212, 168, 67, 0.15);
}

.editor-stats {
  display: flex;
  gap: 20px;
  padding: 10px 0;
  color: var(--ink-light);
  font-size: 14px;
  border-top: 1px solid var(--border-ink);
  margin-top: 10px;
}

.ai-panel {
  height: fit-content;
  display: flex;
  flex-direction: column;
  gap: 15px;
  padding: 16px;
}

.ai-panel h3 {
  color: var(--cinnabar);
  margin-bottom: 10px;
  font-size: 15px;
  letter-spacing: 1px;
}

.ai-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.ai-tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--border-color, #333);
  padding-bottom: 8px;
}

.ai-tab {
  flex: 1;
  padding: 6px 8px;
  font-size: 12px;
  background: transparent;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-secondary, #aaa);
  cursor: pointer;
  transition: all 0.2s;
}

.ai-tab.active {
  background: var(--accent-color, #8b0000);
  color: #fff;
  border-color: var(--accent-color, #8b0000);
}

.ai-context-preview,
.ai-quality-report,
.ai-reader-sim,
.ai-publish {
  max-height: 400px;
  overflow-y: auto;
}

.reader-overview {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  text-align: center;
}

.reader-avg-score {
  font-size: 18px;
  font-weight: bold;
  color: #d4a017;
}

.reader-continue-rate {
  font-size: 14px;
  color: var(--text-secondary, #aaa);
}

.reader-concerns h4 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.concern-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid #ffc107;
  margin-bottom: 3px;
}

.reader-profile-card {
  padding: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
}

.profile-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.profile-name {
  font-weight: bold;
  font-size: 14px;
}

.profile-score {
  font-weight: bold;
  font-size: 16px;
}

.profile-score.score-good {
  color: #28a745;
}
.profile-score.score-ok {
  color: #ffc107;
}
.profile-score.score-bad {
  color: #dc3545;
}

.profile-continue {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.profile-fav,
.profile-least {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 3px;
}

.profile-concerns {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin: 4px 0;
}

.concern-tag {
  font-size: 10px;
  padding: 2px 6px;
  background: rgba(255, 193, 7, 0.15);
  border-radius: 3px;
  color: #ffc107;
}

.profile-one-liner {
  font-size: 11px;
  font-style: italic;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
}

.publish-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.publish-result {
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-top: 8px;
}

.publish-path {
  font-size: 12px;
  color: #28a745;
  word-break: break-all;
}

.cover-prompt h5 {
  font-size: 13px;
  margin: 8px 0 4px;
}

.cover-prompt pre {
  font-size: 11px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
}

.anti-slop-section,
.rule-audit-section,
.ai-detect-section {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.anti-slop-section h4,
.rule-audit-section h4,
.ai-detect-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
}

.slop-score-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  margin-bottom: 8px;
  font-size: 13px;
}

.score-good {
  color: #28a745;
}
.score-ok {
  color: #ffc107;
}
.score-bad {
  color: #dc3545;
}

.ai-detect-score-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  margin-bottom: 6px;
  font-size: 13px;
  gap: 8px;
}

.ai-detect-prob-bar {
  height: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 8px;
}

.ai-detect-fill {
  height: 100%;
  border-radius: 3px;
  background: linear-gradient(90deg, #28a745, #ffc107, #dc3545);
  transition: width 0.5s ease;
}

.cost-info {
  margin-top: 12px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  overflow: hidden;
}

.cost-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.cost-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.cost-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.cost-item {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  padding: 2px 0;
}

.ai-foreshadow {
  max-height: 400px;
  overflow-y: auto;
}

.foreshadow-stats {
  display: flex;
  gap: 12px;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
  margin-bottom: 10px;
  justify-content: space-around;
}

.fs-stat {
  font-size: 12px;
  color: var(--text-secondary, #aaa);
}

.foreshadow-card {
  padding: 8px 10px;
  margin-bottom: 6px;
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  border-left: 3px solid var(--border-color, #333);
}

.foreshadow-card.status-planted,
.foreshadow-card.status-active {
  border-left-color: #28a745;
}

.foreshadow-card.status-resolved {
  border-left-color: #6c757d;
  opacity: 0.7;
}

.foreshadow-card.status-overdue {
  border-left-color: #dc3545;
}

.fs-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.fs-name {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  font-weight: 500;
}

.fs-status-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  font-weight: bold;
  text-transform: uppercase;
}

.badge-planted,
.badge-active {
  background: rgba(40, 167, 69, 0.2);
  color: #28a745;
}
.badge-resolved {
  background: rgba(108, 117, 125, 0.2);
  color: #6c757d;
}
.badge-overdue {
  background: rgba(220, 53, 69, 0.2);
  color: #dc3545;
}

.fs-meta {
  display: flex;
  gap: 10px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.fs-urgency {
  font-weight: bold;
}
.urgency-high {
  color: #dc3545;
}
.urgency-medium {
  color: #ffc107;
}
.urgency-low {
  color: #28a745;
}

.fs-desc {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  line-height: 1.4;
}

.ai-branch {
  max-height: 400px;
  overflow-y: auto;
}

.branch-choice-card {
  padding: 10px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
  cursor: pointer;
  transition: border-color 0.2s;
}

.branch-choice-card:hover {
  border-color: #d4a017;
}

.choice-text {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  margin-bottom: 4px;
}

.choice-meta {
  display: flex;
  gap: 8px;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-bottom: 4px;
}

.choice-tone {
  background: rgba(212, 160, 23, 0.15);
  color: #d4a017;
  padding: 1px 6px;
  border-radius: 3px;
}

.choice-vars {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.var-tag {
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
}

.var-up {
  background: rgba(40, 167, 69, 0.15);
  color: #28a745;
}
.var-down {
  background: rgba(220, 53, 69, 0.15);
  color: #dc3545;
}

.branch-variables {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.branch-variables h4 {
  font-size: 13px;
  margin-bottom: 8px;
}

.var-bar-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.var-label {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  width: 50px;
  text-align: right;
}

.var-bar {
  flex: 1;
  height: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 3px;
  overflow: hidden;
}

.var-fill {
  height: 100%;
  background: linear-gradient(90deg, #d4a017, #28a745);
  border-radius: 3px;
  transition: width 0.3s;
}

.var-value {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  width: 30px;
}

.recent-choices h5 {
  font-size: 12px;
  margin: 8px 0 4px;
  color: var(--text-secondary, #aaa);
}

.recent-choice-item {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  padding: 2px 0;
}

.tkg-stat-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin: 8px 0;
}

.tkg-stat-item {
  text-align: center;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
}

.tkg-stat-value {
  display: block;
  font-size: 20px;
  font-weight: bold;
  color: #d4a017;
}

.tkg-stat-label {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.tkg-type-dist {
  margin-top: 8px;
}

.tkg-type-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
}

.tkg-type-label {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  width: 80px;
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tkg-type-fill {
  flex: 1;
  height: 8px;
  background: linear-gradient(90deg, #d4a017, #28a745);
  border-radius: 4px;
  max-width: 100px;
}

.tkg-type-count {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
}

.tkg-conflicts {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid var(--border-color, #333);
}

.tkg-conflict-card {
  padding: 8px;
  margin-bottom: 6px;
  border-radius: 6px;
  border-left: 3px solid #dc3545;
  background: rgba(220, 53, 69, 0.05);
}

.tkg-conflict-card.severity-warning {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.05);
}

.tkg-conflict-card.severity-info {
  border-left-color: #17a2b8;
  background: rgba(23, 162, 184, 0.05);
}

.conflict-type {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  text-transform: uppercase;
  margin-bottom: 2px;
}

.conflict-desc {
  font-size: 12px;
  color: var(--text-primary, #ddd);
  margin-bottom: 4px;
}

.conflict-suggestion {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.tkg-no-conflicts {
  text-align: center;
  padding: 12px;
  color: var(--text-secondary, #aaa);
}

.tkg-actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
}

.director-mode-section {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.director-mode-section h4 {
  font-size: 13px;
  margin-bottom: 8px;
  color: #d4a017;
}

.director-input-row {
  display: flex;
  gap: 6px;
  align-items: center;
}

.director-input {
  flex: 1;
  padding: 6px 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-primary, #ddd);
  font-size: 13px;
}

.director-input:focus {
  border-color: #d4a017;
  outline: none;
}

.director-type-select {
  padding: 6px 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  color: var(--text-primary, #ddd);
  font-size: 12px;
}

.director-result {
  margin-top: 8px;
  padding: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border: 1px solid var(--border-color, #333);
  border-radius: 6px;
}

.director-result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.director-type-badge {
  font-size: 11px;
  padding: 2px 8px;
  background: rgba(212, 160, 23, 0.15);
  color: #d4a017;
  border-radius: 3px;
}

.btn-tiny {
  font-size: 10px;
  padding: 2px 8px;
}

.director-result-text {
  font-size: 13px;
  color: var(--text-primary, #ddd);
  line-height: 1.7;
  white-space: pre-wrap;
}

.mood-image-overlay {
  position: relative;
  margin: 8px 0;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
}

.mood-image {
  width: 100%;
  max-height: 300px;
  object-fit: cover;
  border-radius: 8px;
  opacity: 0.85;
  transition: opacity 0.3s;
}

.mood-image:hover {
  opacity: 1;
}

.mood-image-close {
  position: absolute;
  top: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  padding: 4px 10px;
  border-radius: 4px;
  font-size: 12px;
  opacity: 0;
  transition: opacity 0.2s;
}

.mood-image-overlay:hover .mood-image-close {
  opacity: 1;
}

.checklist-section {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.checklist-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
  color: #d4a017;
}

.checklist-actions {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}

.checklist-items {
  max-height: 300px;
  overflow-y: auto;
}

.checklist-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 0;
  font-size: 12px;
  color: var(--text-primary, #ddd);
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.checklist-item.item-done {
  opacity: 0.6;
  text-decoration: line-through;
}

.checklist-checkbox {
  font-size: 12px;
}

.checklist-priority {
  font-size: 10px;
}

.priority-must {
  color: #dc3545;
}
.priority-should {
  color: #ffc107;
}
.priority-nice {
  color: #28a745;
}

.checklist-text {
  flex: 1;
}

.checklist-cat {
  font-size: 10px;
  color: var(--text-secondary, #aaa);
  background: rgba(255, 255, 255, 0.05);
  padding: 1px 5px;
  border-radius: 3px;
}

.checklist-report {
  margin-top: 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  padding: 6px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
}

.checklist-warning {
  color: #ffc107;
  margin-left: 8px;
}

.quick-pipeline {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-color, #333);
}

.quick-pipeline h4 {
  font-size: 13px;
  margin-bottom: 6px;
  color: #d4a017;
}

.pipeline-steps {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.pipeline-arrow {
  color: var(--text-secondary, #aaa);
  font-size: 14px;
}

.pipeline-step {
  font-size: 11px;
  padding: 4px 8px;
}

.context-section {
  border: 1px solid var(--border-color, #333);
  border-radius: 4px;
  margin-bottom: 6px;
}

.context-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text-secondary, #aaa);
}

.context-header:hover {
  background: var(--bg-tertiary, #1a1a1a);
}

.context-body {
  padding: 8px 10px;
  border-top: 1px solid var(--border-color, #333);
}

.context-body pre {
  font-size: 12px;
  color: var(--text-primary, #ddd);
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

.quality-scores {
  margin-bottom: 12px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.score-label {
  width: 50px;
  color: var(--text-secondary, #aaa);
}

.score-bar {
  flex: 1;
  height: 8px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 4px;
  overflow: hidden;
}

.score-fill {
  height: 100%;
  background: var(--accent-color, #8b0000);
  border-radius: 4px;
  transition: width 0.3s;
}

.score-fill.overall {
  background: linear-gradient(90deg, var(--accent-color, #8b0000), #d4a017);
}

.score-value {
  width: 30px;
  text-align: right;
  color: var(--text-primary, #ddd);
}

.readability-section {
  margin: 12px 0;
  padding: 10px;
  background: var(--bg-tertiary, #1a1a1a);
  border-radius: 6px;
}

.readability-section h4 {
  margin: 0 0 8px 0;
  font-size: 13px;
}

.readability-score {
  font-size: 28px;
  font-weight: bold;
  color: #d4a017;
  text-align: center;
  margin-bottom: 8px;
}

.readability-details {
  display: flex;
  justify-content: space-around;
  font-size: 11px;
  color: var(--text-secondary, #aaa);
}

.issues-section,
.detailed-issues-section {
  margin-top: 12px;
}

.issues-section h4,
.detailed-issues-section h4 {
  font-size: 13px;
  margin-bottom: 6px;
}

.issue-item {
  padding: 4px 8px;
  font-size: 12px;
  color: var(--text-secondary, #aaa);
  border-left: 2px solid var(--border-color, #333);
  margin-bottom: 4px;
}

.detailed-issue-item {
  padding: 8px;
  margin-bottom: 6px;
  border-radius: 4px;
  border-left: 3px solid var(--border-color, #333);
  font-size: 12px;
}

.detailed-issue-item.severity-critical {
  border-left-color: #dc3545;
  background: rgba(220, 53, 69, 0.1);
}

.detailed-issue-item.severity-warning {
  border-left-color: #ffc107;
  background: rgba(255, 193, 7, 0.1);
}

.detailed-issue-item.severity-info {
  border-left-color: #17a2b8;
  background: rgba(23, 162, 184, 0.1);
}

.issue-badge {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: bold;
  margin-right: 6px;
  text-transform: uppercase;
}

.severity-critical .issue-badge {
  background: #dc3545;
  color: #fff;
}

.severity-warning .issue-badge {
  background: #ffc107;
  color: #000;
}

.severity-info .issue-badge {
  background: #17a2b8;
  color: #fff;
}

.issue-desc {
  color: var(--text-primary, #ddd);
}

.issue-evidence,
.issue-suggestion {
  font-size: 11px;
  color: var(--text-secondary, #aaa);
  margin-top: 4px;
  padding-left: 12px;
}

.btn-small {
  padding: 8px;
  font-size: 13px;
}

.ai-result {
  margin-top: 15px;
  padding: 12px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
}

.ai-result h4 {
  color: var(--gold-accent);
  margin-bottom: 8px;
  font-size: 13px;
}

.result-content {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  max-height: 300px;
  overflow-y: auto;
  white-space: pre-wrap;
}

.ai-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 20px;
}

.ai-loading p {
  color: var(--ink-light);
  font-size: 14px;
}

.stream-progress {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.progress-bar {
  width: 100%;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cinnabar), var(--gold-accent));
  border-radius: 2px;
  transition: width 0.3s ease;
}

.progress-text {
  color: var(--gold-accent);
  font-size: 12px;
}

.ai-outline-input {
  margin-top: 10px;
}

.reference-selector {
  margin-top: 10px;
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  overflow: hidden;
}

.ref-selector-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  background: rgba(212, 168, 67, 0.08);
  cursor: pointer;
  font-size: 13px;
  color: var(--gold-light);
  user-select: none;
}

.ref-selector-header:hover {
  background: rgba(212, 168, 67, 0.15);
}

.toggle-icon {
  font-size: 10px;
}

.ref-selector-body {
  padding: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.ref-loading,
.ref-empty {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 12px;
}

.ref-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ref-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: var(--ink-light);
  transition: all 0.15s ease;
}

.ref-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.ref-item.selected {
  background: rgba(212, 168, 67, 0.12);
  color: var(--gold-light);
  border: 1px solid rgba(212, 168, 67, 0.3);
}

.ref-check {
  flex-shrink: 0;
  width: 16px;
}

.ref-title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ref-genre {
  flex-shrink: 0;
  font-size: 10px;
  padding: 1px 5px;
  background: rgba(194, 58, 43, 0.15);
  border-radius: 8px;
  border: 1px solid var(--border-gold);
}

.ref-selected-info {
  text-align: center;
  padding: 6px;
  font-size: 11px;
  color: var(--gold-accent);
  border-top: 1px solid var(--border-ink);
  margin-top: 6px;
}

.ai-outline-input label {
  color: var(--ink-light);
  font-size: 12px;
  display: block;
  margin-bottom: 4px;
}

.outline-textarea {
  width: 100%;
  padding: 8px 10px;
  background: var(--bg-secondary);
  border: 1px solid var(--border-ink);
  border-radius: 4px;
  color: var(--paper-white);
  font-family: var(--font-primary);
  font-size: 13px;
  line-height: 1.5;
  resize: vertical;
}

.outline-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.ai-result-actions {
  display: flex;
  gap: 8px;
  margin-top: 10px;
}

@media (max-width: 1200px) {
  .editor-layout {
    grid-template-columns: 1fr;
  }

  .outline-panel,
  .ai-panel {
    display: none;
  }

  .outline-panel.mobile-show,
  .ai-panel.mobile-show {
    display: block;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 60px;
    z-index: 200;
    max-height: none;
    border-radius: 0;
    overflow-y: auto;
  }

  .mobile-tab-bar {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    height: 60px;
    background: var(--bg-dark);
    border-top: 1px solid var(--border-gold);
    z-index: 300;
  }

  .mobile-tab {
    flex: 1;
    background: none;
    border: none;
    color: var(--ink-light);
    font-size: 14px;
    font-family: var(--font-primary);
    cursor: pointer;
    transition: all 0.2s;
    padding: 8px;
  }

  .mobile-tab.active {
    color: var(--gold-accent);
    background: rgba(212, 168, 67, 0.08);
  }
}

@media (min-width: 1201px) {
  .mobile-tab-bar {
    display: none;
  }
}
</style>
