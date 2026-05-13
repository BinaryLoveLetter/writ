<template>
  <div class="references-page">
    <h2 class="title-gothic">📖 参考数据库</h2>

    <div
      v-if="refStats"
      class="gothic-card"
      style="
        margin-bottom: 16px;
        padding: 12px 16px;
        display: flex;
        gap: 24px;
        flex-wrap: wrap;
        font-size: 13px;
      "
    >
      <span style="color: var(--jade-light)"
        >📚 总计: {{ refStats.total }} 部</span
      >
      <span style="color: var(--gold-accent)"
        >🔬 已分析: {{ refStats.analyzed }} 部</span
      >
      <span style="color: var(--ink-light)"
        >📝 总字数: {{ (refStats.total_words / 10000).toFixed(0) }} 万字</span
      >
      <span v-if="storageStats" style="color: var(--ink-light)"
        >💾 存储占用:
        {{ (storageStats.total_size_mb || 0).toFixed(0) }} MB</span
      >
      <span v-if="watchFolderPath" style="color: var(--ink-light)"
        >📁 监听: {{ watchFolderPath }}</span
      >
    </div>

    <VectorDiagnosticsPanel
      v-if="showDiagnostics"
      @build-index="buildVectorIndex"
    />

    <div class="search-bar gothic-card" style="margin: 20px 0">
      <input
        v-model="searchQuery"
        class="input-gothic"
        placeholder="🔍 搜索关键词，如：霸道总裁、复仇、穿越..."
        style="width: 100%"
        @input="handleSearch"
      />
      <div
        v-if="searchQuery.trim()"
        style="margin-top: 8px; display: flex; gap: 8px"
      >
        <button
          class="btn-gothic btn-small"
          :disabled="semanticSearching"
          style="border-color: #9c27b0; font-size: 11px"
          @click="semanticSearch"
        >
          {{ semanticSearching ? "⏳ 语义搜索中..." : "🧠 语义搜索" }}
        </button>
      </div>
      <div
        style="margin-top: 8px; display: flex; gap: 8px; align-items: center"
      >
        <button
          class="btn-gothic btn-small"
          :disabled="buildingIndex"
          style="border-color: #e91e63; font-size: 11px"
          @click="buildVectorIndex"
        >
          {{ buildingIndex ? "⏳ 构建索引中..." : "🔮 构建向量索引" }}
        </button>
        <button
          v-if="vectorIndexStats"
          class="btn-gothic btn-small"
          style="border-color: #795548; font-size: 11px"
          @click="loadVectorIndexStats"
        >
          📊 索引状态
        </button>
        <span
          v-if="vectorIndexStats"
          style="font-size: 11px; color: var(--ink-light)"
        >
          📋 {{ vectorIndexStats.total_vectors || 0 }} 条向量 | 模型:
          {{ vectorIndexStats.model || "BGE-M3" }}
        </span>
        <button
          class="btn-gothic btn-small"
          style="border-color: #00bcd4; font-size: 11px"
          @click="showDiagnostics = !showDiagnostics"
        >
          {{ showDiagnostics ? "🔼 收起诊断" : "🔬 检索诊断" }}
        </button>
      </div>
    </div>

    <div style="margin-bottom: 20px; display: flex; gap: 10px; flex-wrap: wrap">
      <button class="btn-gothic btn-small" @click="loadPopular">
        🔥 热门参考
      </button>
      <button class="btn-gothic btn-small" @click="showAddDialog = true">
        ➕ 添加参考
      </button>
      <button
        class="btn-gothic btn-small"
        style="border-color: #4caf50"
        @click="showImportDialog = true"
      >
        📂 批量导入
      </button>
      <button
        class="btn-gothic btn-small"
        style="border-color: #2196f3"
        @click="triggerFileUpload"
      >
        📄 上传TXT
      </button>
      <button
        class="btn-gothic btn-small"
        :disabled="classifying"
        style="border-color: #00bcd4"
        @click="batchClassify"
      >
        {{ classifying ? "⏳ 分类中..." : "🏷️ 批量分类" }}
      </button>
      <button
        class="btn-gothic btn-small"
        style="border-color: #ff9800"
        :disabled="scanningDupes"
        @click="scanDuplicates"
      >
        {{ scanningDupes ? "⏳ 扫描中..." : "🔍 查重扫描" }}
      </button>
      <button
        class="btn-gothic btn-small"
        style="border-color: #9c27b0"
        :disabled="scanningWatch"
        @click="scanWatchFolder"
      >
        {{ scanningWatch ? "⏳ 扫描中..." : "📁 扫描监听文件夹" }}
      </button>
      <button
        class="btn-gothic btn-small"
        style="border-color: #607d8b"
        @click="showStorageDialog = true"
      >
        💾 存储管理
      </button>
      <select
        v-if="genreOptions.length"
        v-model="selectedGenre"
        class="input-gothic"
        style="width: auto; padding: 4px 8px; font-size: 12px"
        @change="filterByGenre"
      >
        <option value="">🏷️ 按题材筛选</option>
        <option v-for="g in genreOptions" :key="g" :value="g">{{ g }}</option>
      </select>
      <input
        ref="fileInput"
        type="file"
        multiple
        accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
        style="display: none"
        @change="handleFileUpload"
      />
      <span v-if="importing" class="import-status">⏳ 导入中...</span>
    </div>

    <div
      v-if="watchResult"
      class="watch-result gothic-card"
      style="margin-bottom: 16px"
    >
      <div
        style="
          display: flex;
          justify-content: space-between;
          align-items: center;
        "
      >
        <h4 style="color: var(--gold-accent); margin: 0">
          📁 监听文件夹扫描结果
        </h4>
        <button
          class="btn-gothic btn-small"
          style="padding: 2px 8px; font-size: 11px"
          @click="watchResult = null"
        >
          关闭
        </button>
      </div>
      <p style="color: var(--ink-light); font-size: 12px; margin: 6px 0">
        {{ watchResult.message }}
      </p>
      <div style="display: flex; gap: 16px; flex-wrap: wrap; margin-top: 8px">
        <span style="color: var(--jade-light)"
          >✅ 导入: {{ watchResult.imported }}</span
        >
        <span style="color: var(--gold-accent)"
          >⏭️ 跳过: {{ watchResult.skipped }}</span
        >
        <span style="color: var(--cinnabar-light)"
          >❌ 失败: {{ watchResult.failed }}</span
        >
        <span v-if="watchResult.remaining > 0" style="color: var(--ink-light)"
          >📦 剩余: {{ watchResult.remaining }}</span
        >
      </div>
      <div
        v-if="
          watchResult.type_stats && Object.keys(watchResult.type_stats).length
        "
        style="margin-top: 8px"
      >
        <span style="color: var(--ink-light); font-size: 12px">按类型：</span>
        <span
          v-for="(count, ext) in watchResult.type_stats"
          :key="ext"
          style="color: var(--paper-white); font-size: 12px; margin-left: 8px"
          >{{ ext }}: {{ count }}</span
        >
      </div>
      <div
        v-if="
          watchResult.skip_reasons &&
          Object.keys(watchResult.skip_reasons).length
        "
        style="margin-top: 4px"
      >
        <span style="color: var(--ink-light); font-size: 12px">跳过原因：</span>
        <span
          v-for="(count, reason) in watchResult.skip_reasons"
          :key="reason"
          style="color: var(--gold-accent); font-size: 12px; margin-left: 8px"
          >{{ reason }}: {{ count }}</span
        >
      </div>
      <div
        v-if="watchResult.ignored && Object.keys(watchResult.ignored).length"
        style="margin-top: 4px"
      >
        <span style="color: var(--ink-light); font-size: 12px"
          >忽略的无效文件：</span
        >
        <span
          v-for="(count, ext) in watchResult.ignored"
          :key="ext"
          style="color: var(--ink-medium); font-size: 12px; margin-left: 8px"
          >{{ ext }}: {{ count }}</span
        >
      </div>
      <div v-if="watchResult.remaining > 0" style="margin-top: 8px">
        <button
          class="btn-gothic btn-small"
          :disabled="scanningWatch"
          @click="scanWatchFolder"
        >
          {{ scanningWatch ? "⏳ 继续导入..." : "▶️ 继续导入剩余" }}
        </button>
      </div>
      <p style="color: var(--ink-medium); font-size: 11px; margin-top: 6px">
        📂 监听路径: {{ watchResult.watch_folder }}
      </p>
    </div>

    <div v-if="loading && references.length === 0" class="loading-container">
      <div class="loading-gothic"></div>
    </div>

    <EmptyState
      v-else-if="references.length === 0"
      icon="📖"
      title="尚无典籍"
      description="点击「批量导入」或「上传TXT」添入藏书阁"
    />

    <div
      v-else
      ref="scrollContainer"
      class="ref-list-container"
      @scroll="onScroll"
    >
      <div class="ref-list-header">
        <span class="col-title">标题</span>
        <span class="col-author">作者</span>
        <span class="col-words">字数</span>
        <span class="col-chapters">章节</span>
        <span class="col-genre">题材</span>
        <span class="col-status">状态</span>
        <span class="col-actions">操作</span>
      </div>
      <div
        v-for="ref in references"
        :key="ref.id"
        class="ref-list-row"
        @click="previewReference(ref)"
      >
        <span class="col-title" :title="ref.title">{{ ref.title }}</span>
        <span class="col-author">{{ ref.author || "匿名" }}</span>
        <span class="col-words">{{
          ref.word_count ? (ref.word_count / 10000).toFixed(1) + "万" : "-"
        }}</span>
        <span class="col-chapters">{{ ref.chapter_count || "-" }}</span>
        <span class="col-genre">
          <span
            v-if="ref.plot_types"
            class="tag-mini"
            @click.stop="editTags(ref, 'plot_types')"
            >{{ ref.plot_types }}</span
          >
          <span v-else class="tag-add" @click.stop="editTags(ref, 'plot_types')"
            >+题材</span
          >
        </span>
        <span class="col-status">
          <span
            v-if="ref.analysis_status === 'analyzing'"
            class="status-analyzing"
            >⏳</span
          >
          <span
            v-else-if="
              ref.analysis_status === 'completed' && isDeepAnalyzed(ref)
            "
            class="status-done"
            >🔬</span
          >
          <span v-else-if="ref.analysis_status === 'failed'" class="status-fail"
            >❌</span
          >
          <span v-else class="status-pending">○</span>
        </span>
        <span class="col-actions" @click.stop>
          <button
            class="action-btn"
            title="预览全文"
            @click="previewReference(ref)"
          >
            👁️
          </button>
          <button
            class="action-btn"
            :disabled="
              analyzingRefId === ref.id || ref.analysis_status === 'analyzing'
            "
            title="深挖风格"
            @click="deepAnalyze(ref)"
          >
            🔬
          </button>
          <button
            class="action-btn"
            title="编辑标签"
            @click="editTags(ref, 'tags')"
          >
            🏷️
          </button>
          <button
            class="action-btn action-delete"
            title="删除"
            @click="deleteReference(ref.id)"
          >
            🗑️
          </button>
        </span>
      </div>
      <div v-if="referenceStore.loading" class="scroll-loading">
        ⏳ 加载中...
      </div>
      <div v-else-if="!referenceStore.hasMore" class="scroll-end">
        共 {{ referenceStore.totalCount }} 部典籍
      </div>
    </div>

    <div
      v-if="showAddDialog"
      class="modal-overlay"
      @click.self="showAddDialog = false"
      @keydown.escape="showAddDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="添加参考作品"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 20px">添加参考作品</h3>

        <div class="form-group">
          <label>标题 *</label>
          <input
            v-model="newRef.title"
            class="input-gothic"
            placeholder="作品标题"
          />
        </div>
        <div class="form-group">
          <label>作者</label>
          <input
            v-model="newRef.author"
            class="input-gothic"
            placeholder="作者名"
          />
        </div>
        <div class="form-group">
          <label>剧情类型</label>
          <input
            v-model="newRef.plot_types"
            class="input-gothic"
            placeholder="例如：都市,言情,复仇"
          />
        </div>
        <div class="form-group">
          <label>标签</label>
          <input
            v-model="newRef.tags"
            class="input-gothic"
            placeholder="例如：甜宠,虐恋,爽文"
          />
        </div>
        <div class="form-group">
          <label>简介</label>
          <textarea
            v-model="newRef.summary"
            class="input-gothic"
            rows="3"
            placeholder="作品简介..."
          ></textarea>
        </div>

        <div class="modal-actions">
          <button class="btn-gothic" @click="addReference">添加</button>
          <button
            class="btn-gothic"
            style="border-color: var(--ink-medium)"
            @click="showAddDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showImportDialog"
      class="modal-overlay"
      @click.self="showImportDialog = false"
      @keydown.escape="showImportDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="批量导入"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 20px">
          📂 批量导入参考网文
        </h3>

        <div class="import-tabs">
          <button
            :class="['tab-btn', { active: importTab === 'json' }]"
            @click="importTab = 'json'"
          >
            📋 JSON导入
          </button>
          <button
            :class="['tab-btn', { active: importTab === 'txt' }]"
            @click="importTab = 'txt'"
          >
            📄 批量上传
          </button>
          <button
            :class="['tab-btn', { active: importTab === 'single' }]"
            @click="importTab = 'single'"
          >
            📑 单文件上传
          </button>
          <button
            :class="['tab-btn', { active: importTab === 'directory' }]"
            @click="importTab = 'directory'"
          >
            📂 目录导入
          </button>
          <button
            :class="['tab-btn', { active: importTab === 'links' }]"
            @click="importTab = 'links'"
          >
            🔗 链接导入
          </button>
        </div>

        <div v-if="importTab === 'json'" class="import-section">
          <p class="import-hint">
            将网文数据以JSON数组格式粘贴到下方，每条包含
            title（必填）、author、plot_types、tags、summary 字段。
          </p>
          <textarea
            v-model="jsonImportData"
            class="input-gothic import-textarea"
            rows="10"
            placeholder='[
  {
    "title": "斗破苍穹",
    "author": "天蚕土豆",
    "plot_types": "玄幻,热血",
    "tags": "废柴逆袭,升级流",
    "summary": "三十年河东三十年河西，莫欺少年穷..."
  }
]'
          ></textarea>
          <div class="modal-actions">
            <button
              class="btn-gothic"
              :disabled="!jsonImportData.trim()"
              @click="batchImportJson"
            >
              🚀 导入
            </button>
            <button
              class="btn-gothic"
              style="border-color: var(--ink-medium)"
              @click="showImportDialog = false"
            >
              取消
            </button>
          </div>
        </div>

        <div v-if="importTab === 'txt'" class="import-section">
          <p class="import-hint">
            选择一个或多个 .txt
            文件，系统会自动从文件名和内容提取标题和摘要。支持批量选择。
          </p>
          <div
            class="upload-area"
            @click="triggerBatchUpload"
            @dragover.prevent
            @drop.prevent="handleDrop"
          >
            <input
              ref="batchFileInput"
              type="file"
              multiple
              accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
              style="display: none"
              @change="handleBatchUpload"
            />
            <p class="upload-icon">📁</p>
            <p>点击选择文件 或 拖拽文件到此处</p>
            <p class="upload-hint">支持 txt/epub/pdf/mobi/azw3/html，可多选</p>
          </div>
          <div v-if="uploadResults.length > 0" class="upload-results">
            <h4>导入结果：</h4>
            <div
              v-for="(result, index) in uploadResults"
              :key="index"
              :class="['result-item', result.success ? 'success' : 'fail']"
            >
              <span
                >{{ result.success ? "✅" : "❌" }}
                {{ result.filename || result.title }}</span
              >
              <span class="result-msg">{{ result.message }}</span>
            </div>
          </div>
        </div>

        <div v-if="importTab === 'single'" class="import-section">
          <p class="import-hint">
            上传单个文件，系统将返回详细的分析结果（风格特征、章节预览等）。支持
            txt/epub/pdf/mobi/azw3/html 格式。
          </p>
          <div
            class="upload-area"
            @click="triggerSingleUpload"
            @dragover.prevent
            @drop.prevent="handleSingleDrop"
          >
            <input
              ref="singleFileInput"
              type="file"
              accept=".txt,.epub,.pdf,.mobi,.azw3,.html,.htm"
              style="display: none"
              @change="handleSingleUpload"
            />
            <p class="upload-icon">📑</p>
            <p>点击选择单个文件</p>
            <p class="upload-hint">单文件上传将返回更详细的分析结果</p>
          </div>
          <div v-if="singleUploadResult" class="upload-results">
            <h4>导入结果：</h4>
            <div class="result-item success">
              <span>✅ {{ singleUploadResult.title || "未知标题" }}</span>
              <span class="result-msg">{{ singleUploadResult.message }}</span>
            </div>
            <div
              v-if="singleUploadResult.word_count"
              class="single-result-detail"
            >
              <span
                >📝 字数:
                {{ (singleUploadResult.word_count / 10000).toFixed(1) }}万</span
              >
              <span>📖 章节: {{ singleUploadResult.chapter_count || 0 }}</span>
              <span
                >📋 格式: {{ singleUploadResult.format_info || "txt" }}</span
              >
              <span v-if="singleUploadResult.analysis_status === 'analyzing'"
                >⏳ 正在自动分析风格...</span
              >
            </div>
            <div
              v-if="singleUploadResult.style_notes"
              class="single-style-notes"
            >
              <h5>🎨 风格特征</h5>
              <p>{{ singleUploadResult.style_notes }}</p>
            </div>
            <div
              v-if="
                singleUploadResult.chapters_preview &&
                singleUploadResult.chapters_preview.length
              "
              class="single-chapters-preview"
            >
              <h5>
                📋 章节预览 (前{{
                  Math.min(singleUploadResult.chapters_preview.length, 5)
                }}章)
              </h5>
              <div
                v-for="(ch, idx) in singleUploadResult.chapters_preview.slice(
                  0,
                  5,
                )"
                :key="idx"
                class="chapter-preview-item"
              >
                <span class="ch-idx">{{ idx + 1 }}</span>
                <span class="ch-name">{{ ch.title || ch }}</span>
              </div>
            </div>
          </div>
        </div>

        <div v-if="importTab === 'directory'" class="import-section">
          <p class="import-hint">
            输入本地目录路径，系统将扫描目录中的所有支持格式的文件并批量导入。与「扫描监听文件夹」不同，此处可指定任意目录。
          </p>
          <div class="form-group">
            <label>目录路径 *</label>
            <input
              v-model="directoryPath"
              class="input-gothic"
              placeholder="例如：D:\novels\玄幻 或 /home/user/novels"
            />
          </div>
          <div
            class="form-group"
            style="display: flex; gap: 16px; align-items: center"
          >
            <label
              style="display: flex; align-items: center; gap: 6px; margin: 0"
            >
              <input v-model="directoryRecursive" type="checkbox" />
              递归扫描子目录
            </label>
            <label
              style="display: flex; align-items: center; gap: 6px; margin: 0"
            >
              <input v-model="directoryAutoAnalyze" type="checkbox" />
              自动AI分析
            </label>
          </div>
          <div class="form-group">
            <label>最大文件数</label>
            <input
              v-model.number="directoryMaxFiles"
              type="number"
              class="input-gothic"
              min="1"
              max="10000"
              style="width: 120px"
            />
          </div>
          <div class="modal-actions">
            <button
              class="btn-gothic"
              :disabled="!directoryPath.trim() || directoryImporting"
              @click="importDirectory"
            >
              {{ directoryImporting ? "⏳ 导入中..." : "📂 开始导入" }}
            </button>
          </div>
          <div v-if="directoryResult" class="upload-results">
            <h4>导入结果：</h4>
            <div
              class="result-item"
              :class="directoryResult.failed > 0 ? 'warning' : 'success'"
            >
              <span>✅ 导入: {{ directoryResult.imported }} 部</span>
              <span class="result-msg"
                >跳过: {{ directoryResult.skipped }} | 失败:
                {{ directoryResult.failed }}</span
              >
            </div>
            <div
              v-if="directoryResult.errors && directoryResult.errors.length"
              class="directory-errors"
            >
              <div
                v-for="(err, idx) in directoryResult.errors.slice(0, 5)"
                :key="idx"
                class="result-item fail"
              >
                <span>❌ {{ err }}</span>
              </div>
              <div v-if="directoryResult.errors.length > 5" class="result-msg">
                ...还有 {{ directoryResult.errors.length - 5 }} 个错误
              </div>
            </div>
          </div>
        </div>

        <div v-if="importTab === 'links'" class="import-section">
          <p class="import-hint">
            输入网文链接（每行一个），支持 HTTP/HTTPS 链接和 thunder://
            迅雷链接。系统将自动抓取内容并导入。
          </p>
          <div class="form-group">
            <label>链接列表 *</label>
            <textarea
              v-model="linkUrls"
              class="input-gothic import-textarea"
              rows="6"
              placeholder="https://www.example.com/novel/12345&#10;https://another-site.com/book/abc&#10;thunder://QUFodHRw..."
            ></textarea>
          </div>
          <div
            class="form-group"
            style="display: flex; gap: 16px; align-items: center"
          >
            <label
              style="display: flex; align-items: center; gap: 6px; margin: 0"
            >
              <input v-model="linksAutoAnalyze" type="checkbox" /> 自动AI分析
            </label>
          </div>
          <div class="modal-actions">
            <button
              class="btn-gothic"
              :disabled="!linkUrls.trim() || linksImporting"
              @click="importLinks"
            >
              {{ linksImporting ? "⏳ 导入中..." : "🔗 开始导入" }}
            </button>
          </div>
          <div v-if="linksResult" class="upload-results">
            <h4>导入结果：</h4>
            <div
              class="result-item"
              :class="linksResult.failed > 0 ? 'warning' : 'success'"
            >
              <span>✅ 成功: {{ linksResult.imported }} 部</span>
              <span class="result-msg">失败: {{ linksResult.failed }}</span>
            </div>
            <div
              v-if="linksResult.results && linksResult.results.length"
              class="link-results"
            >
              <div
                v-for="(r, idx) in linksResult.results"
                :key="idx"
                :class="['result-item', r.success ? 'success' : 'fail']"
              >
                <span
                  >{{ r.success ? "✅" : "❌" }} {{ r.title || r.url }}</span
                >
                <span class="result-msg">{{
                  r.success ? "导入成功" : r.message || "导入失败"
                }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div
      v-if="showPreviewDialog"
      class="modal-overlay"
      @click.self="showPreviewDialog = false"
      @keydown.escape="showPreviewDialog = false"
    >
      <div
        class="modal-content gothic-card preview-modal"
        role="dialog"
        aria-modal="true"
        aria-label="全文阅读"
      >
        <div class="preview-header">
          <h3>📖 {{ previewRef?.title }}</h3>
          <div class="preview-header-actions">
            <button
              class="toggle-chapters-btn"
              :title="showChapterList ? '隐藏目录' : '显示目录'"
              @click="showChapterList = !showChapterList"
            >
              📋
            </button>
            <button
              class="close-btn"
              aria-label="关闭预览"
              @click="showPreviewDialog = false"
            >
              ×
            </button>
          </div>
        </div>
        <div class="preview-meta">
          <span v-if="previewRef?.author">✍️ {{ previewRef.author }}</span>
          <span v-if="previewRef?.word_count"
            >📝 {{ (previewRef.word_count / 10000).toFixed(1) }}万字</span
          >
          <span v-if="previewRef?.chapter_count"
            >📖 {{ previewRef.chapter_count }}章</span
          >
          <span v-if="previewRef?.plot_types"
            >📚 {{ previewRef.plot_types }}</span
          >
        </div>
        <div class="reader-layout">
          <div v-if="showChapterList" class="chapter-sidebar">
            <div class="chapter-sidebar-header">
              <span>📋 目录</span>
              <span class="chapter-count">{{ chapterList.length }}章</span>
            </div>
            <div v-if="chapterLoading" class="chapter-loading">
              ⏳ 加载目录...
            </div>
            <div v-else class="chapter-list">
              <div
                v-for="ch in chapterList"
                :key="ch.index"
                :class="[
                  'chapter-item',
                  { active: currentChapterIndex === ch.index },
                ]"
                :title="ch.title"
                @click="jumpToChapter(ch.index)"
              >
                <span class="chapter-index">{{ ch.index + 1 }}</span>
                <span class="chapter-title">{{ ch.title }}</span>
              </div>
            </div>
          </div>
          <div class="reader-main">
            <div v-if="currentChapterTitle" class="current-chapter-title">
              {{ currentChapterTitle }}
            </div>
            <div
              ref="previewContentRef"
              class="preview-content"
              @scroll="onReaderScroll"
            >
              <div v-if="previewLoading" class="preview-loading">
                ⏳ 加载中...
              </div>
              <pre v-else>{{ previewText || "暂无内容" }}</pre>
              <div v-if="previewLoadingMore" class="preview-loading-more">
                ⏳ 加载更多...
              </div>
            </div>
            <div class="reader-nav">
              <button
                class="btn-gothic btn-small"
                :disabled="currentChapterIndex <= 0 || previewLoading"
                @click="prevChapter"
              >
                ⬅ 上一章
              </button>
              <span v-if="chapterList.length > 0" class="reader-progress">
                {{ currentChapterIndex + 1 }} / {{ chapterList.length }}
              </span>
              <span v-else-if="previewTotalLength > 0" class="reader-progress">
                已读
                {{
                  Math.min(
                    previewOffset + previewText.length,
                    previewTotalLength,
                  ).toLocaleString()
                }}
                / {{ previewTotalLength.toLocaleString() }} 字
              </span>
              <button
                class="btn-gothic btn-small"
                :disabled="!hasNextChapter || previewLoading"
                @click="nextChapter"
              >
                下一章 ➡
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div
      v-if="showDupeDialog"
      class="modal-overlay"
      @click.self="showDupeDialog = false"
      @keydown.escape="showDupeDialog = false"
    >
      <div
        class="modal-content gothic-card dupe-modal"
        role="dialog"
        aria-modal="true"
        aria-label="查重扫描"
      >
        <div class="preview-header">
          <h3>🔍 重复扫描结果</h3>
          <button
            class="close-btn"
            aria-label="关闭"
            @click="showDupeDialog = false"
          >
            ×
          </button>
        </div>

        <div v-if="dupeStats" class="dupe-stats">
          <span>📚 总计 {{ dupeStats.total_refs }} 部</span>
          <span>🔴 内容完全相同 {{ dupeStats.content_exact_groups }} 组</span>
          <span>🟠 标题完全相同 {{ dupeStats.title_exact_groups }} 组</span>
          <span>🟡 内容相似 {{ dupeStats.content_similar_groups }} 组</span>
          <span>🔵 标题相似 {{ dupeStats.title_fuzzy_groups }} 组</span>
          <span>🗑️ 可删除 {{ dupeStats.total_removable }} 条</span>
        </div>

        <div v-if="dupeGroups.length === 0" class="dupe-empty">
          🎉 未发现重复小说，典籍库非常整洁！
        </div>

        <div v-else class="dupe-groups">
          <div v-for="(group, gi) in dupeGroups" :key="gi" class="dupe-group">
            <div class="dupe-group-header" :class="group.match_type">
              <span v-if="group.match_type === 'content_exact'"
                >🔴 内容完全相同</span
              >
              <span v-else-if="group.match_type === 'title_exact'"
                >🟠 标题完全相同</span
              >
              <span v-else-if="group.match_type === 'content_similar'"
                >🟡 内容相似 ({{ (group.similarity * 100).toFixed(0) }}%)</span
              >
              <span v-else
                >🔵 标题相似 ({{ (group.similarity * 100).toFixed(0) }}%)</span
              >
              <span class="dupe-group-title">{{ group.normalized_title }}</span>
            </div>
            <div v-if="group.match_detail" class="dupe-match-detail">
              {{ group.match_detail }}
            </div>
            <div v-if="group.content_preview" class="dupe-content-preview">
              「{{ group.content_preview }}...」
            </div>
            <div
              v-for="item in group.items"
              :key="item.id"
              class="dupe-item"
              :class="{ selected: dupeSelectedIds.includes(item.id) }"
            >
              <label class="dupe-item-label">
                <input
                  type="checkbox"
                  :checked="dupeSelectedIds.includes(item.id)"
                  @change="toggleDupeSelection(item.id)"
                />
                <span class="dupe-item-info">
                  <strong>{{ item.title }}</strong>
                  <span class="dupe-item-meta">
                    {{ item.author || "匿名" }} ·
                    {{
                      item.word_count
                        ? (item.word_count / 10000).toFixed(1) + "万字"
                        : "未知"
                    }}
                  </span>
                </span>
              </label>
            </div>
          </div>
        </div>

        <div v-if="dupeSelectedIds.length > 0" class="dupe-actions">
          <span class="dupe-selected-count"
            >已选 {{ dupeSelectedIds.length }} 条待删除</span
          >
          <button
            class="btn-gothic"
            style="border-color: #f44336; color: #f44336"
            @click="removeSelectedDupes"
          >
            🗑️ 删除选中 ({{ dupeSelectedIds.length }})
          </button>
          <button
            class="btn-gothic"
            style="border-color: var(--ink-medium)"
            @click="showDupeDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showTagDialog"
      class="modal-overlay"
      @click.self="showTagDialog = false"
      @keydown.escape="showTagDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="编辑标签"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 16px">
          🏷️ 编辑标签 — {{ tagEditRef?.title }}
        </h3>
        <div class="form-group">
          <label>{{
            tagEditField === "plot_types" ? "题材类型" : "自定义标签"
          }}</label>
          <input
            v-model="tagEditValue"
            class="input-gothic"
            :placeholder="
              tagEditField === 'plot_types'
                ? '例如：玄幻,修仙'
                : '例如：爽文,甜宠'
            "
          />
        </div>
        <div class="modal-actions">
          <button class="btn-gothic" @click="saveTags">保存</button>
          <button
            class="btn-gothic"
            style="border-color: var(--ink-medium)"
            @click="showTagDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>

    <div
      v-if="showStorageDialog"
      class="modal-overlay"
      @click.self="showStorageDialog = false"
      @keydown.escape="showStorageDialog = false"
    >
      <div
        class="modal-content gothic-card"
        role="dialog"
        aria-modal="true"
        aria-label="存储管理"
      >
        <h3 class="cinnabar-text" style="margin-bottom: 16px">💾 存储管理</h3>

        <div
          v-if="storageStats"
          class="storage-info-section"
          style="margin-bottom: 16px"
        >
          <div
            style="
              display: flex;
              gap: 16px;
              flex-wrap: wrap;
              font-size: 13px;
              color: var(--ink-light);
            "
          >
            <span>📊 总条目: {{ storageStats.total_refs || 0 }}</span>
            <span>📁 文件存储: {{ storageStats.file_stored || 0 }} 部</span>
            <span>💾 数据库存储: {{ storageStats.db_stored || 0 }} 部</span>
            <span
              >📦 总大小:
              {{ (storageStats.total_size_mb || 0).toFixed(1) }} MB</span
            >
          </div>
        </div>

        <div class="storage-section" style="margin-bottom: 20px">
          <h4
            style="
              color: var(--gold-light);
              margin-bottom: 10px;
              font-size: 14px;
            "
          >
            📦 数据迁移
          </h4>
          <p
            style="
              color: var(--ink-light);
              font-size: 12px;
              margin-bottom: 10px;
            "
          >
            将数据库中的全文数据迁移到文件系统，减少数据库体积，提升查询性能。迁移后原文仍可正常访问。
          </p>
          <button
            class="btn-gothic btn-small"
            :disabled="migrating"
            style="border-color: #2196f3"
            @click="migrateToFiles"
          >
            {{ migrating ? "⏳ 迁移中..." : "🔄 执行迁移" }}
          </button>
          <div
            v-if="migrateResult"
            style="margin-top: 8px; font-size: 12px; color: var(--jade-light)"
          >
            ✅ {{ migrateResult.message }}
          </div>
        </div>

        <div class="storage-section">
          <h4
            style="
              color: var(--gold-light);
              margin-bottom: 10px;
              font-size: 14px;
            "
          >
            ⚙️ 存储策略
          </h4>
          <p
            style="
              color: var(--ink-light);
              font-size: 12px;
              margin-bottom: 10px;
            "
          >
            对已分析的参考小说应用存储策略，控制全文数据的保留方式。
          </p>
          <div
            style="
              display: flex;
              gap: 8px;
              flex-wrap: wrap;
              margin-bottom: 10px;
            "
          >
            <button
              class="btn-gothic btn-small"
              :disabled="applyingPolicy"
              style="border-color: #4caf50"
              @click="applyStoragePolicy('keep')"
            >
              📚 保留全文
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="applyingPolicy"
              style="border-color: #ff9800"
              @click="applyStoragePolicy('compress')"
            >
              🗜️ 压缩存储
            </button>
            <button
              class="btn-gothic btn-small"
              :disabled="applyingPolicy"
              style="border-color: #f44336"
              @click="applyStoragePolicy('purge')"
            >
              🗑️ 清除全文
            </button>
          </div>
          <div
            style="
              font-size: 11px;
              color: var(--ink-medium);
              margin-bottom: 8px;
            "
          >
            <span
              >📚 保留 = 保留原文 | 🗜️ 压缩 = 仅保留摘要+风格 | 🗑️ 清除 =
              仅保留元数据</span
            >
          </div>
          <div
            v-if="policyResult"
            style="font-size: 12px; color: var(--jade-light)"
          >
            ✅ {{ policyResult.message }}
          </div>
        </div>

        <div class="modal-actions" style="margin-top: 20px">
          <button
            class="btn-gothic"
            style="border-color: var(--ink-medium)"
            @click="showStorageDialog = false"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, computed } from "vue";
import { useRoute } from "vue-router";
import axios from "../utils/axios";
import { useReferenceStore } from "../stores/reference";
import EmptyState from "../components/EmptyState.vue";
import VectorDiagnosticsPanel from "../components/VectorDiagnosticsPanel.vue";

import { showToast } from "../utils/toast";
import { useConfirm } from "../composables/useConfirm";
const referenceStore = useReferenceStore();
const route = useRoute();
const { confirm } = useConfirm();

const references = computed(() => referenceStore.references);
const loading = computed(() => referenceStore.loading);
const searchQuery = ref("");
const showAddDialog = ref(false);
const showImportDialog = ref(false);
const showPreviewDialog = ref(false);
const importing = ref(false);
const importTab = ref("json");
const jsonImportData = ref("");
const uploadResults = ref([]);
const fileInput = ref(null);
const batchFileInput = ref(null);
const previewRef = ref(null);
const previewText = ref("");
const previewLoading = ref(false);
const previewLoadingMore = ref(false);
const previewOffset = ref(0);
const previewTotalLength = ref(0);
const previewHasMore = ref(false);
const previewContentRef = ref(null);
const showChapterList = ref(false);
const chapterList = ref([]);
const chapterLoading = ref(false);
const currentChapterIndex = ref(-1);
const currentChapterTitle = ref("");
const hasNextChapter = ref(false);
const scrollContainer = ref(null);
const analyzingRefId = ref(null);
const scanningDupes = ref(false);
const scanningWatch = ref(false);
const watchResult = ref(null);
const showDupeDialog = ref(false);
const dupeGroups = ref([]);
const dupeStats = ref(null);
const dupeSelectedIds = ref([]);

const refStats = ref(null);
const storageStats = ref(null);
const watchFolderPath = ref("");
const semanticSearching = ref(false);
const genreOptions = ref([]);
const selectedGenre = ref("");
const showTagDialog = ref(false);
const tagEditRef = ref(null);
const tagEditField = ref("tags");
const tagEditValue = ref("");

const singleFileInput = ref(null);
const singleUploadResult = ref(null);
const directoryPath = ref("");
const directoryRecursive = ref(true);
const directoryAutoAnalyze = ref(true);
const directoryMaxFiles = ref(1000);
const directoryImporting = ref(false);
const directoryResult = ref(null);
const linkUrls = ref("");
const linksAutoAnalyze = ref(true);
const linksImporting = ref(false);
const linksResult = ref(null);

const classifying = ref(false);
const showStorageDialog = ref(false);
const migrating = ref(false);
const migrateResult = ref(null);
const applyingPolicy = ref(false);
const policyResult = ref(null);

const buildingIndex = ref(false);
const vectorIndexStats = ref(null);
const showDiagnostics = ref(false);

const newRef = ref({
  title: "",
  author: "",
  plot_types: "",
  tags: "",
  summary: "",
});

let searchTimer = null;

onMounted(() => {
  referenceStore.fetchReferences();
  loadRefStats();
  loadStorageStats();
  loadWatchFolderPath();
  loadGenreTaxonomy();

  loadVectorIndexStats();

  if (route.query.open === "diagnostics") {
    showDiagnostics.value = true;
  }
});

onUnmounted(() => {
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
});

async function loadReferences() {
  await referenceStore.fetchReferences();
}

async function handleSearch() {
  if (searchTimer) clearTimeout(searchTimer);

  searchTimer = setTimeout(async () => {
    if (!searchQuery.value.trim()) {
      referenceStore.fetchReferences();
      return;
    }

    try {
      const response = await axios.post("/references/smart-search", {
        query: searchQuery.value,
        limit: 20,
      });
      const searchData = response.data.data || response.data;
      referenceStore.references = searchData;
      showToast(`找到 ${searchData?.length || 0} 个相关参考`, "success");
    } catch (error) {
      console.error("搜索失败:", error);
      showToast("搜索失败", "error");
    }
  }, 500);
}

async function loadPopular() {
  try {
    const response = await axios.get("/references/popular?limit=20");
    referenceStore.references = response.data.data || response.data || [];
    showToast("已加载热门参考", "success");
  } catch (error) {
    showToast("加载失败", "error");
  }
}

async function addReference() {
  if (!newRef.value.title) {
    showToast("请输入标题", "warning");
    return;
  }

  try {
    await referenceStore.addReference(newRef.value);
    showAddDialog.value = false;
    resetForm();
    showToast("参考添加成功！", "success");
  } catch (error) {
    console.error("添加失败:", error);
    showToast("添加失败", "error");
  }
}

async function deleteReference(refId) {
  const ok = await confirm("确定要删除此参考作品吗？", {
    title: "删除参考",
    type: "danger",
  });
  if (!ok) return;

  try {
    await referenceStore.deleteReference(refId);
    showToast("已删除", "success");
  } catch (error) {
    showToast("删除失败", "error");
  }
}

async function previewReference(refItem) {
  incrementView(refItem);
  previewRef.value = refItem;
  showPreviewDialog.value = true;
  previewText.value = "";
  previewOffset.value = 0;
  previewTotalLength.value = 0;
  previewHasMore.value = false;
  previewLoading.value = true;
  currentChapterIndex.value = -1;
  currentChapterTitle.value = "";
  chapterList.value = [];
  showChapterList.value = false;

  try {
    const chResponse = await axios.get(`/references/${refItem.id}/chapters`);
    const chData = chResponse.data.data;
    if (chData.chapters && chData.chapters.length > 0) {
      chapterList.value = chData.chapters;
      showChapterList.value = true;
      await loadChapterText(0);
      return;
    }

    const response = await axios.get(
      `/references/${refItem.id}/full-text?offset=0&limit=100000`,
    );
    const data = response.data.data;
    previewText.value = data.text || "暂无内容";
    previewOffset.value = data.offset || 0;
    previewTotalLength.value = data.total_length || 0;
    previewHasMore.value = data.has_more || false;
    currentChapterIndex.value = -1;
    hasNextChapter.value = false;
  } catch (error) {
    console.error("加载全文失败:", error);
    previewText.value = refItem.summary || "暂无内容";
  } finally {
    previewLoading.value = false;
  }
}

async function loadChapterText(chapterIndex) {
  if (!previewRef.value) return;
  previewLoading.value = true;
  previewText.value = "";

  try {
    const response = await axios.get(
      `/references/${previewRef.value.id}/chapters/${chapterIndex}`,
    );
    const data = response.data.data;
    previewText.value = data.text || "暂无内容";
    currentChapterIndex.value = data.chapter_index;
    currentChapterTitle.value = data.chapter_title || "";
    hasNextChapter.value =
      data.next_index !== null && data.next_index !== undefined;
    previewTotalLength.value = 0;
    previewHasMore.value = false;

    if (previewContentRef.value) {
      previewContentRef.value.scrollTop = 0;
    }
  } catch (error) {
    console.error("加载章节失败:", error);
    previewText.value = "加载失败";
  } finally {
    previewLoading.value = false;
  }
}

function jumpToChapter(index) {
  loadChapterText(index);
}

function prevChapter() {
  if (currentChapterIndex.value > 0) {
    loadChapterText(currentChapterIndex.value - 1);
  }
}

function nextChapter() {
  if (hasNextChapter.value) {
    loadChapterText(currentChapterIndex.value + 1);
  }
}

async function loadMoreText() {
  if (!previewRef.value || previewLoadingMore.value || !previewHasMore.value)
    return;
  previewLoadingMore.value = true;

  try {
    const nextOffset = previewOffset.value + previewText.value.length;
    const response = await axios.get(
      `/references/${previewRef.value.id}/full-text?offset=${nextOffset}&limit=100000`,
    );
    const data = response.data.data;
    previewText.value += data.text || "";
    previewOffset.value = nextOffset;
    previewHasMore.value = data.has_more || false;
  } catch (error) {
    console.error("加载更多失败:", error);
  } finally {
    previewLoadingMore.value = false;
  }
}

function onReaderScroll() {
  const el = previewContentRef.value;
  if (!el || previewLoadingMore.value || !previewHasMore.value) return;
  if (el.scrollHeight - el.scrollTop - el.clientHeight < 200) {
    loadMoreText();
  }
}

async function batchImportJson() {
  if (!jsonImportData.value.trim()) return;

  try {
    const items = JSON.parse(jsonImportData.value);
    if (!Array.isArray(items)) {
      showToast("数据格式错误：需要JSON数组", "error");
      return;
    }

    importing.value = true;
    const response = await axios.post("/references/batch-import", items);
    const d = response.data.data;

    showToast(d.message, d.fail_count > 0 ? "warning" : "success");

    if (d.errors && d.errors.length > 0) {
      console.warn("导入错误:", d.errors);
    }

    jsonImportData.value = "";
    showImportDialog.value = false;
    loadReferences();
  } catch (error) {
    console.error("批量导入失败:", error);
    if (error instanceof SyntaxError) {
      showToast("JSON格式错误，请检查语法", "error");
    } else {
      showToast(
        "导入失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    }
  } finally {
    importing.value = false;
  }
}

function triggerFileUpload() {
  fileInput.value?.click();
}

async function handleFileUpload(event) {
  const files = event.target.files;
  if (!files || files.length === 0) return;

  importing.value = true;
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  try {
    const response = await axios.post(
      "/references/batch-upload-txt",
      formData,
      {
        headers: { "Content-Type": "multipart/form-data" },
      },
    );

    showToast(
      response.data.data.message,
      response.data.data.fail_count > 0 ? "warning" : "success",
    );
    loadReferences();
  } catch (error) {
    console.error("上传失败:", error);
    showToast(
      "上传失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    importing.value = false;
    event.target.value = "";
  }
}

function triggerBatchUpload() {
  batchFileInput.value?.click();
}

async function handleBatchUpload(event) {
  const files = event.target.files;
  if (!files || files.length === 0) return;

  importing.value = true;
  uploadResults.value = [];

  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  try {
    const response = await axios.post(
      "/references/batch-upload-txt",
      formData,
      {
        headers: { "Content-Type": "multipart/form-data" },
      },
    );

    uploadResults.value = response.data.data.results || [];
    showToast(
      response.data.data.message,
      response.data.data.fail_count > 0 ? "warning" : "success",
    );
    loadReferences();
  } catch (error) {
    console.error("上传失败:", error);
    showToast("上传失败", "error");
  } finally {
    importing.value = false;
    event.target.value = "";
  }
}

function handleDrop(event) {
  const files = event.dataTransfer?.files;
  if (!files || files.length === 0) return;

  const formData = new FormData();
  for (const file of files) {
    if (
      file.name.endsWith(".txt") ||
      file.name.endsWith(".epub") ||
      file.name.endsWith(".pdf") ||
      file.name.endsWith(".mobi") ||
      file.name.endsWith(".azw3") ||
      file.name.endsWith(".html") ||
      file.name.endsWith(".htm")
    ) {
      formData.append("files", file);
    }
  }

  if (!formData.has("files")) {
    showToast("请上传支持的文件格式（txt/epub/pdf/mobi/azw3/html）", "warning");
    return;
  }

  importing.value = true;
  uploadResults.value = [];

  axios
    .post("/references/batch-upload-txt", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((response) => {
      uploadResults.value = response.data.data.results || [];
      showToast(
        response.data.data.message,
        response.data.data.fail_count > 0 ? "warning" : "success",
      );
      loadReferences();
    })
    .catch((error) => {
      showToast("上传失败", "error");
    })
    .finally(() => {
      importing.value = false;
    });
}

function resetForm() {
  newRef.value = {
    title: "",
    author: "",
    plot_types: "",
    tags: "",
    summary: "",
  };
}

function isDeepAnalyzed(ref) {
  if (!ref.style_notes) return false;
  try {
    const parsed = JSON.parse(ref.style_notes);
    return !!(parsed.language_style || parsed.rhythm || parsed.plot_patterns);
  } catch {
    return false;
  }
}

async function scanWatchFolder() {
  scanningWatch.value = true;
  try {
    const res = await axios.post("/references/scan-watch-folder", null, {
      timeout: 300000,
    });
    const data = res.data.data || res.data;
    watchResult.value = data;
    if (data.imported > 0) {
      referenceStore.fetchReferences();
    }
    showToast(
      data.message || `导入${data.imported}部，跳过${data.skipped}部`,
      data.imported > 0 ? "success" : "info",
    );
  } catch (error) {
    showToast(
      "扫描失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    scanningWatch.value = false;
  }
}

async function scanDuplicates() {
  scanningDupes.value = true;
  dupeSelectedIds.value = [];
  try {
    const response = await axios.get(
      "/references/scan-duplicates?similarity=0.85",
    );
    if (response.data.success) {
      dupeGroups.value = response.data.data.duplicate_groups;
      dupeStats.value = response.data.data.stats;
      showDupeDialog.value = true;

      for (const group of dupeGroups.value) {
        if (
          (group.match_type === "content_exact" ||
            group.match_type === "title_exact") &&
          group.items.length > 1
        ) {
          for (let i = 1; i < group.items.length; i++) {
            dupeSelectedIds.value.push(group.items[i].id);
          }
        }
      }

      if (dupeGroups.value.length === 0) {
        showToast("🎉 未发现重复小说！", "success");
      } else {
        const ce = dupeStats.value.content_exact_groups;
        const te = dupeStats.value.title_exact_groups;
        const cs = dupeStats.value.content_similar_groups;
        const tf = dupeStats.value.title_fuzzy_groups;
        showToast(
          `发现 ${ce}组内容相同、${te}组标题相同、${cs}组内容相似、${tf}组标题相似`,
          "info",
        );
      }
    }
  } catch (error) {
    showToast(
      "查重扫描失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    scanningDupes.value = false;
  }
}

function toggleDupeSelection(refId) {
  const idx = dupeSelectedIds.value.indexOf(refId);
  if (idx >= 0) {
    dupeSelectedIds.value.splice(idx, 1);
  } else {
    dupeSelectedIds.value.push(refId);
  }
}

function onScroll() {
  const el = scrollContainer.value;
  if (!el || referenceStore.loading || !referenceStore.hasMore) return;
  const threshold = 100;
  if (el.scrollHeight - el.scrollTop - el.clientHeight < threshold) {
    referenceStore.loadMore();
  }
}

async function removeSelectedDupes() {
  if (dupeSelectedIds.value.length === 0) {
    showToast("请先选择要删除的重复项", "warning");
    return;
  }

  const confirmed = await confirm(
    `确定删除 ${dupeSelectedIds.value.length} 条重复参考小说？此操作不可撤销。`,
    { title: "批量删除", type: "danger", confirmText: "确认删除" },
  );
  if (!confirmed) return;

  try {
    const response = await axios.post(
      "/references/remove-duplicates",
      dupeSelectedIds.value,
    );
    if (response.data.success) {
      showToast(response.data.data.message, "success");
      showDupeDialog.value = false;
      referenceStore.fetchReferences();
    }
  } catch (error) {
    showToast(
      "删除失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  }
}

async function deepAnalyze(ref) {
  analyzingRefId.value = ref.id;
  try {
    const response = await axios.post(`/references/deep-analyze/${ref.id}`);
    if (response.data.success) {
      const d = response.data.data;
      showToast(d.message, "success");
      ref.style_notes = JSON.stringify(d.analysis);
      ref.analysis_status = "completed";
    }
  } catch (error) {
    console.error("深度分析失败:", error);
    showToast(
      "深度分析失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
    ref.analysis_status = "failed";
  } finally {
    analyzingRefId.value = null;
  }
}

async function loadRefStats() {
  try {
    const { data } = await axios.get("/references/stats");
    if (data.success) refStats.value = data.data;
  } catch {
    showToast("加载统计信息失败", "warning");
  }
}

async function loadStorageStats() {
  try {
    const { data } = await axios.get("/references/storage-stats");
    if (data.success) storageStats.value = data.data;
  } catch {
    showToast("加载存储统计失败", "warning");
  }
}

async function loadWatchFolderPath() {
  try {
    const { data } = await axios.get("/references/watch-folder-path");
    if (data.success) watchFolderPath.value = data.data?.path || "";
  } catch {
    showToast("加载监听路径失败", "warning");
  }
}

async function loadGenreTaxonomy() {
  try {
    const { data } = await axios.get("/references/genre-taxonomy");
    if (data.success && data.data) {
      const genres = [];
      for (const [key, val] of Object.entries(data.data)) {
        if (val.sub_types) genres.push(...val.sub_types);
        genres.push(key);
      }
      genreOptions.value = [...new Set(genres)];
    }
  } catch (e) {
    console.warn("加载题材分类失败:", e);
  }
}

async function semanticSearch() {
  if (!searchQuery.value.trim()) return;
  semanticSearching.value = true;
  try {
    const { data } = await axios.post("/references/semantic-search", {
      query: searchQuery.value.trim(),
      top_k: 20,
    });
    if (data.success && data.data) {
      referenceStore.references = data.data;
      if (data.meta?.degraded_to_keyword) {
        showToast(
          `语义检索不可用，已降级关键词搜索：${data.data.length} 条结果`,
          "warning",
        );
        return;
      }
      showToast(`语义搜索找到 ${data.data.length} 条结果`, "success");
    }
  } catch (error) {
    showToast(
      "语义搜索失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    semanticSearching.value = false;
  }
}

async function filterByGenre() {
  if (!selectedGenre.value) {
    referenceStore.fetchReferences();
    return;
  }
  try {
    const { data } = await axios.get(
      `/references/by-type/${encodeURIComponent(selectedGenre.value)}`,
    );
    if (data.success) {
      referenceStore.references = data.data || [];
    }
  } catch (error) {
    showToast("筛选失败", "error");
  }
}

function editTags(ref, field) {
  tagEditRef.value = ref;
  tagEditField.value = field;
  tagEditValue.value = ref[field] || "";
  showTagDialog.value = true;
}

async function saveTags() {
  if (!tagEditRef.value) return;
  try {
    await axios.put(`/references/${tagEditRef.value.id}/tags`, {
      [tagEditField.value]: tagEditValue.value,
    });
    tagEditRef.value[tagEditField.value] = tagEditValue.value;
    showTagDialog.value = false;
    showToast("标签已更新", "success");
  } catch (error) {
    showToast(
      "更新失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  }
}

async function incrementView(refItem) {
  try {
    await axios.put(`/references/increment-view/${refItem.id}`);
    if (refItem.view_count !== undefined) refItem.view_count++;
  } catch (e) {
    console.warn("浏览计数更新失败:", e);
  }
}

function triggerSingleUpload() {
  singleFileInput.value?.click();
}

async function handleSingleUpload(event) {
  const file = event.target.files?.[0];
  if (!file) return;

  importing.value = true;
  singleUploadResult.value = null;
  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await axios.post("/references/upload-txt", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 300000,
    });
    singleUploadResult.value = response.data.data || {};
    showToast(response.data.data?.message || "上传成功", "success");
    loadReferences();
    loadRefStats();
  } catch (error) {
    showToast(
      "上传失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    importing.value = false;
    event.target.value = "";
  }
}

function handleSingleDrop(event) {
  const file = event.dataTransfer?.files?.[0];
  if (!file) return;

  importing.value = true;
  singleUploadResult.value = null;
  const formData = new FormData();
  formData.append("file", file);

  axios
    .post("/references/upload-txt", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 300000,
    })
    .then((response) => {
      singleUploadResult.value = response.data.data || {};
      showToast(response.data.data?.message || "上传成功", "success");
      loadReferences();
      loadRefStats();
    })
    .catch((error) => {
      showToast(
        "上传失败: " + (error.response?.data?.detail || "未知错误"),
        "error",
      );
    })
    .finally(() => {
      importing.value = false;
    });
}

async function importDirectory() {
  if (!directoryPath.value.trim()) return;

  directoryImporting.value = true;
  directoryResult.value = null;
  try {
    const response = await axios.post(
      "/references/import-directory",
      {
        directory: directoryPath.value.trim(),
        recursive: directoryRecursive.value,
        auto_analyze: directoryAutoAnalyze.value,
        max_files: directoryMaxFiles.value,
      },
      { timeout: 600000 },
    );
    directoryResult.value = response.data.data || {};
    showToast(
      response.data.data?.message || "导入完成",
      response.data.data?.failed > 0 ? "warning" : "success",
    );
    loadReferences();
    loadRefStats();
  } catch (error) {
    showToast(
      "目录导入失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    directoryImporting.value = false;
  }
}

async function importLinks() {
  if (!linkUrls.value.trim()) return;

  const urls = linkUrls.value
    .trim()
    .split("\n")
    .map((u) => u.trim())
    .filter((u) => u);
  if (urls.length === 0) {
    showToast("请输入至少一个链接", "warning");
    return;
  }

  linksImporting.value = true;
  linksResult.value = null;
  try {
    const response = await axios.post(
      "/references/import-links",
      {
        urls: urls,
        auto_analyze: linksAutoAnalyze.value,
      },
      { timeout: 600000 },
    );
    linksResult.value = response.data.data || {};
    showToast(
      response.data.data?.message || "链接导入完成",
      response.data.data?.failed > 0 ? "warning" : "success",
    );
    loadReferences();
    loadRefStats();
  } catch (error) {
    showToast(
      "链接导入失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    linksImporting.value = false;
  }
}

async function batchClassify() {
  classifying.value = true;
  try {
    const { data } = await axios.post("/references/batch-classify", null, {
      timeout: 600000,
    });
    if (data.success) {
      const d = data.data;
      showToast(
        `分类完成：共 ${d.total_unclassified} 部未分类，成功分类 ${d.classified} 部`,
        d.classified > 0 ? "success" : "info",
      );
      loadReferences();
      loadGenreTaxonomy();
    }
  } catch (error) {
    showToast(
      "批量分类失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    classifying.value = false;
  }
}

async function migrateToFiles() {
  migrating.value = true;
  migrateResult.value = null;
  try {
    const { data } = await axios.post("/references/migrate-to-files", null, {
      timeout: 600000,
    });
    if (data.success) {
      migrateResult.value = data.data;
      showToast(data.data?.message || "迁移完成", "success");
      loadStorageStats();
    }
  } catch (error) {
    showToast(
      "迁移失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    migrating.value = false;
  }
}

async function applyStoragePolicy(policy) {
  const policyNames = {
    keep: "保留全文",
    compress: "压缩存储",
    purge: "清除全文",
  };
  const ok = await confirm(
    `确定对所有已分析参考小说应用「${policyNames[policy]}」策略？${policy === "purge" ? "此操作不可撤销！" : ""}`,
    {
      title: "存储策略",
      type: policy === "purge" ? "danger" : "warning",
      confirmText: "确认应用",
    },
  );
  if (!ok) return;

  applyingPolicy.value = true;
  policyResult.value = null;
  try {
    const { data } = await axios.post(
      "/references/apply-storage-policy",
      { policy },
      { timeout: 600000 },
    );
    if (data.success) {
      policyResult.value = data.data;
      showToast(data.data?.message || "策略已应用", "success");
      loadStorageStats();
    }
  } catch (error) {
    showToast(
      "策略应用失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    applyingPolicy.value = false;
  }
}

async function buildVectorIndex() {
  buildingIndex.value = true;
  try {
    const { data } = await axios.post("/references/build-vector-index", null, {
      timeout: 600000,
    });
    if (data.success) {
      showToast("向量索引构建完成", "success");
      loadVectorIndexStats();
    }
  } catch (error) {
    showToast(
      "向量索引构建失败: " + (error.response?.data?.detail || "未知错误"),
      "error",
    );
  } finally {
    buildingIndex.value = false;
  }
}

async function loadVectorIndexStats() {
  try {
    const { data } = await axios.get("/references/vector-index-stats");
    if (data.success) {
      vectorIndexStats.value = data.data;
    }
  } catch {
    showToast("加载向量索引统计失败", "warning");
  }
}
</script>

<style scoped>
.references-page {
  animation: fadeIn 0.6s ease-in;
}

.loading-container {
  display: flex;
  justify-content: center;
  padding: 60px;
}

.ref-list-container {
  max-height: calc(100vh - 260px);
  overflow-y: auto;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  background: rgba(0, 0, 0, 0.15);
}

.ref-list-header {
  display: grid;
  grid-template-columns: 1fr 80px 60px 50px 100px 40px 90px;
  gap: 4px;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.1);
  border-bottom: 1px solid var(--border-gold);
  font-size: 11px;
  font-weight: bold;
  color: var(--gold-light);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  position: sticky;
  top: 0;
  z-index: 1;
}

.ref-list-row {
  display: grid;
  grid-template-columns: 1fr 80px 60px 50px 100px 40px 90px;
  gap: 4px;
  padding: 6px 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  font-size: 12px;
  color: var(--paper-white);
  cursor: pointer;
  transition: background 0.15s;
  align-items: center;
}

.ref-list-row:hover {
  background: rgba(212, 168, 67, 0.08);
}

.ref-list-row:nth-child(even) {
  background: rgba(0, 0, 0, 0.1);
}

.ref-list-row:nth-child(even):hover {
  background: rgba(212, 168, 67, 0.08);
}

.col-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-weight: 500;
}

.col-author {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink-light);
  font-size: 11px;
}

.col-words,
.col-chapters {
  text-align: center;
  color: var(--ink-light);
  font-size: 11px;
}

.col-genre {
  overflow: hidden;
}

.col-status {
  text-align: center;
}

.col-actions {
  display: flex;
  gap: 2px;
  justify-content: center;
}

.tag-mini {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  background: rgba(212, 168, 67, 0.15);
  color: var(--gold-light);
  cursor: pointer;
  max-width: 90px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tag-mini:hover {
  background: rgba(212, 168, 67, 0.3);
}

.tag-add {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 3px;
  border: 1px dashed rgba(212, 168, 67, 0.3);
  color: var(--ink-light);
  cursor: pointer;
}

.tag-add:hover {
  border-color: var(--gold-light);
  color: var(--gold-light);
}

.status-analyzing {
  color: #ff9800;
}
.status-done {
  color: #4caf50;
}
.status-fail {
  color: #f44336;
}
.status-pending {
  color: var(--ink-light);
  opacity: 0.4;
}

.action-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 13px;
  padding: 2px 4px;
  border-radius: 3px;
  opacity: 0.6;
  transition: opacity 0.15s;
}

.action-btn:hover {
  opacity: 1;
}

.action-btn:disabled {
  opacity: 0.3;
  cursor: not-allowed;
}

.action-delete:hover {
  color: #f44336;
}

.scroll-loading,
.scroll-end {
  text-align: center;
  padding: 12px;
  font-size: 12px;
  color: var(--ink-light);
}

.scroll-end {
  color: var(--gold-light);
  opacity: 0.6;
}

.reference-grid {
  display: none;
}

.reference-card {
  display: none;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.card-header h3 {
  color: var(--paper-white);
  margin-bottom: 10px;
  font-size: 18px;
  flex: 1;
  letter-spacing: 1px;
}

.delete-btn {
  background: none;
  border: none;
  color: var(--ink-medium);
  font-size: 16px;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
  transition: all 0.2s;
}

.delete-btn:hover {
  color: #ff4444;
  background: rgba(255, 0, 0, 0.1);
}

.ref-author {
  color: var(--cinnabar);
  font-size: 14px;
  margin-bottom: 10px;
}

.ref-summary {
  color: var(--ink-light);
  font-size: 13px;
  line-height: 1.6;
  margin-bottom: 15px;
  min-height: 40px;
}

.ref-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.tag {
  background: rgba(194, 58, 43, 0.15);
  color: var(--ink-light);
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
  border: 1px solid var(--border-gold);
}

.tag.clickable {
  cursor: pointer;
  transition: all 0.2s ease;
}

.tag.clickable:hover {
  background: rgba(212, 168, 67, 0.25);
  border-color: var(--gold-accent);
  color: var(--gold-light);
}

.btn-small {
  padding: 10px 20px;
  font-size: 14px;
}

.import-status {
  color: var(--cinnabar);
  font-size: 14px;
  display: flex;
  align-items: center;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.85);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  backdrop-filter: blur(5px);
}

.modal-content {
  max-width: 700px;
  width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--ink-light);
  margin-bottom: 8px;
  font-size: 14px;
  letter-spacing: 1px;
}

textarea.input-gothic {
  resize: vertical;
  min-height: 60px;
}

.modal-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--border-ink);
}

.import-tabs {
  display: flex;
  gap: 0;
  margin-bottom: 20px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  overflow: hidden;
}

.tab-btn {
  flex: 1;
  padding: 12px 20px;
  background: var(--bg-dark);
  border: none;
  color: var(--ink-light);
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.tab-btn:hover {
  background: rgba(194, 58, 43, 0.1);
  color: var(--paper-white);
}

.tab-btn.active {
  background: var(--cinnabar);
  color: white;
}

.import-section {
  min-height: 200px;
}

.import-hint {
  color: var(--ink-light);
  font-size: 13px;
  margin-bottom: 16px;
  line-height: 1.6;
}

.import-textarea {
  font-family: "Courier New", monospace;
  font-size: 13px;
  line-height: 1.5;
}

.upload-area {
  border: 2px dashed var(--border-gold);
  border-radius: 8px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
  color: var(--ink-light);
}

.upload-area:hover {
  border-color: var(--cinnabar);
  background: rgba(194, 58, 43, 0.05);
}

.upload-icon {
  font-size: 48px;
  margin: 0 0 10px 0;
}

.upload-hint {
  font-size: 12px;
  color: var(--ink-light);
  margin-top: 8px;
}

.upload-results {
  margin-top: 20px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  padding: 16px;
  max-height: 200px;
  overflow-y: auto;
}

.upload-results h4 {
  color: var(--cinnabar);
  margin: 0 0 12px 0;
  letter-spacing: 1px;
}

.result-item {
  padding: 6px 0;
  font-size: 13px;
  display: flex;
  justify-content: space-between;
}

.result-item.success {
  color: #4caf50;
}

.result-item.fail {
  color: #ff4444;
}

.result-msg {
  color: var(--ink-light);
  font-size: 12px;
}

.ref-stats {
  display: flex;
  gap: 12px;
  margin-bottom: 10px;
  font-size: 13px;
  color: var(--ink-light);
}

.card-actions {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-gold);
}

.preview-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  padding: 4px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
}

.preview-btn:hover {
  border-color: var(--cinnabar);
  color: var(--cinnabar);
}

.analyze-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--gold-light);
  padding: 4px 12px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  transition: all 0.2s;
  font-family: var(--font-primary);
}

.analyze-btn:hover:not(:disabled) {
  border-color: var(--gold-accent);
  background: rgba(212, 168, 67, 0.08);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.analyze-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.analyze-btn.analyzing {
  animation: pulse 1.5s ease-in-out infinite;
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

.deep-analyzed-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 8px;
  background: rgba(212, 168, 67, 0.15);
  border: 1px solid var(--gold-accent);
  border-radius: 3px;
  color: var(--gold-light);
  font-size: 11px;
  letter-spacing: 1px;
}

.analysis-status {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 2px 8px;
  border-radius: 3px;
  font-size: 11px;
  letter-spacing: 1px;
}

.analysis-status.analyzing {
  background: rgba(59, 130, 246, 0.15);
  border: 1px solid rgba(59, 130, 246, 0.4);
  color: #93c5fd;
  animation: pulse 1.5s ease-in-out infinite;
}

.analysis-status.failed {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.4);
  color: #fca5a5;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.preview-modal {
  max-width: 1100px;
  width: 98%;
  max-height: 95vh;
  display: flex;
  flex-direction: column;
}

.preview-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border-gold);
  flex-shrink: 0;
}

.preview-header h3 {
  color: var(--cinnabar);
  margin: 0;
  letter-spacing: 1px;
  font-size: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.preview-header-actions {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-shrink: 0;
}

.toggle-chapters-btn {
  background: none;
  border: 1px solid var(--border-gold);
  color: var(--ink-light);
  font-size: 16px;
  cursor: pointer;
  padding: 2px 8px;
  border-radius: 4px;
  transition: all 0.2s;
}

.toggle-chapters-btn:hover {
  border-color: var(--gold-light);
  color: var(--gold-light);
}

.close-btn {
  background: none;
  border: none;
  color: var(--ink-light);
  font-size: 28px;
  cursor: pointer;
  line-height: 1;
}

.close-btn:hover {
  color: var(--cinnabar);
}

.preview-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  color: var(--ink-light);
  font-size: 12px;
  flex-shrink: 0;
}

.reader-layout {
  display: flex;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.chapter-sidebar {
  width: 220px;
  min-width: 220px;
  border-right: 1px solid var(--border-gold);
  display: flex;
  flex-direction: column;
  background: rgba(0, 0, 0, 0.15);
  flex-shrink: 0;
}

.chapter-sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-gold);
  color: var(--gold-light);
  font-size: 13px;
  font-weight: bold;
}

.chapter-count {
  font-size: 11px;
  color: var(--ink-light);
  font-weight: normal;
}

.chapter-loading {
  text-align: center;
  padding: 20px;
  color: var(--ink-light);
}

.chapter-list {
  overflow-y: auto;
  flex: 1;
}

.chapter-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  transition: background 0.15s;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-item:hover {
  background: rgba(212, 168, 67, 0.08);
  color: var(--paper-white);
}

.chapter-item.active {
  background: rgba(212, 168, 67, 0.15);
  color: var(--gold-light);
  border-left: 2px solid var(--gold-accent);
}

.chapter-index {
  font-size: 10px;
  color: var(--ink-light);
  min-width: 24px;
  text-align: right;
  opacity: 0.5;
}

.chapter-item.active .chapter-index {
  color: var(--gold-light);
  opacity: 1;
}

.chapter-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.reader-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.current-chapter-title {
  text-align: center;
  padding: 8px 16px;
  color: var(--gold-light);
  font-size: 15px;
  font-weight: bold;
  letter-spacing: 2px;
  border-bottom: 1px solid rgba(212, 168, 67, 0.2);
  flex-shrink: 0;
  background: rgba(212, 168, 67, 0.05);
}

.preview-content {
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  padding: 20px;
  flex: 1;
  overflow-y: auto;
  min-height: 0;
}

.preview-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.8;
  color: var(--paper-white);
  margin: 0;
}

.preview-loading {
  text-align: center;
  padding: 40px;
  color: var(--ink-light);
  font-size: 16px;
}

.preview-loading-more {
  text-align: center;
  padding: 12px;
  color: var(--ink-light);
  font-size: 13px;
}

.reader-nav {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: 12px 0 0;
  border-top: 1px solid var(--border-gold);
  margin-top: 12px;
  flex-shrink: 0;
}

.reader-progress {
  color: var(--gold-light);
  font-size: 12px;
  background: rgba(212, 168, 67, 0.1);
  padding: 4px 12px;
  border-radius: 3px;
}

.dupe-modal {
  max-width: 750px;
  max-height: 85vh;
}

.dupe-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 6px;
  margin-bottom: 16px;
  font-size: 13px;
  color: var(--ink-light);
}

.dupe-empty {
  text-align: center;
  padding: 40px;
  font-size: 16px;
  color: var(--gold-light);
}

.dupe-groups {
  max-height: 50vh;
  overflow-y: auto;
  padding-right: 8px;
}

.dupe-group {
  margin-bottom: 16px;
  border: 1px solid var(--border-gold);
  border-radius: 6px;
  overflow: hidden;
}

.dupe-group-header {
  padding: 8px 12px;
  font-size: 13px;
  font-weight: bold;
  display: flex;
  align-items: center;
  gap: 8px;
}

.dupe-group-header.exact {
  background: rgba(244, 67, 54, 0.15);
  color: #f44336;
}

.dupe-group-header.fuzzy {
  background: rgba(255, 152, 0, 0.15);
  color: #ff9800;
}

.dupe-group-header.content_exact {
  background: rgba(244, 67, 54, 0.2);
  color: #f44336;
}

.dupe-group-header.title_exact {
  background: rgba(255, 87, 34, 0.15);
  color: #ff5722;
}

.dupe-group-header.content_similar {
  background: rgba(255, 152, 0, 0.15);
  color: #ff9800;
}

.dupe-group-header.title_fuzzy {
  background: rgba(33, 150, 243, 0.15);
  color: #2196f3;
}

.dupe-match-detail {
  padding: 4px 12px;
  font-size: 11px;
  color: var(--ink-light);
  background: rgba(0, 0, 0, 0.1);
}

.dupe-content-preview {
  padding: 6px 12px;
  font-size: 11px;
  color: var(--gold-light);
  background: rgba(212, 168, 67, 0.05);
  font-style: italic;
  max-height: 40px;
  overflow: hidden;
}

.dupe-group-title {
  color: var(--paper-white);
  font-weight: normal;
  font-size: 12px;
}

.dupe-item {
  padding: 8px 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
  transition: background 0.2s;
}

.dupe-item.selected {
  background: rgba(244, 67, 54, 0.08);
}

.dupe-item-label {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
}

.dupe-item-label input[type="checkbox"] {
  width: 16px;
  height: 16px;
  accent-color: #f44336;
  cursor: pointer;
}

.dupe-item-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dupe-item-info strong {
  font-size: 13px;
  color: var(--paper-white);
}

.dupe-item-meta {
  font-size: 11px;
  color: var(--ink-light);
}

.dupe-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 0 0;
  border-top: 1px solid var(--border-gold);
  margin-top: 16px;
}

.dupe-selected-count {
  color: var(--ink-light);
  font-size: 13px;
  flex: 1;
}

.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 20px 0;
  margin-top: 16px;
  border-top: 1px solid var(--border-gold);
}

.pagination-info {
  color: var(--ink-light);
  font-size: 13px;
}

.pagination-done {
  color: var(--gold-light);
  font-size: 13px;
}

.cinnabar-text {
  color: var(--cinnabar);
  letter-spacing: 1px;
}

.single-result-detail {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  padding: 8px 0;
  font-size: 12px;
  color: var(--ink-light);
}

.single-style-notes {
  margin-top: 8px;
  padding: 8px 12px;
  background: rgba(212, 168, 67, 0.05);
  border: 1px solid rgba(212, 168, 67, 0.2);
  border-radius: 4px;
}

.single-style-notes h5 {
  color: var(--gold-light);
  margin: 0 0 6px 0;
  font-size: 12px;
}

.single-style-notes p {
  color: var(--ink-light);
  font-size: 12px;
  line-height: 1.6;
  margin: 0;
  white-space: pre-wrap;
}

.single-chapters-preview {
  margin-top: 8px;
}

.single-chapters-preview h5 {
  color: var(--gold-light);
  margin: 0 0 6px 0;
  font-size: 12px;
}

.chapter-preview-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 12px;
  color: var(--ink-light);
}

.chapter-preview-item .ch-idx {
  color: var(--gold-light);
  min-width: 20px;
  text-align: right;
  font-size: 10px;
}

.chapter-preview-item .ch-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.directory-errors {
  margin-top: 8px;
}

.link-results {
  margin-top: 8px;
}
</style>
