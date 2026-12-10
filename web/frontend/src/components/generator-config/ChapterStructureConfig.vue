<template>
  <div>
    <div class="form-group">
      <label>总章节数</label>
      <input
        type="number"
        :value="config.total_chapters"
        min="1"
        :max="config.long_serial_mode ? 5000 : 1000"
        placeholder="例如：67"
        class="input-gothic"
        @input="updateConfig({ total_chapters: Number($event.target.value) })"
      />
      <small>
        当前预估总字数：{{ estimatedWords }}万字；{{
          config.long_serial_mode
            ? "长篇模式上限 5000 章"
            : "普通模式上限 1000 章"
        }}
      </small>
      <div class="param-explain">
        <p>
          <b>自动流程分型：</b>
          {{
            scaleFlowLabel(config)
          }}。系统会按篇幅调整上下文包、伏笔密度、结尾策略和自检重点。
        </p>
      </div>
    </div>

    <div class="form-group">
      <label>每章字数</label>
      <input
        type="number"
        :value="config.chapter_length"
        min="1000"
        max="10000"
        step="500"
        placeholder="例如：3000"
        class="input-gothic"
        @input="updateConfig({ chapter_length: Number($event.target.value) })"
      />
      <small>一般网文每章2000-4000字</small>
      <div class="param-explain">
        <p>
          💡
          <b>字数说明：</b
          >这是AI生成时的目标字数，实际生成字数会有±20%的浮动。2000字适合快节奏爽文，3000字是主流网文章节长度，4000字以上适合细节丰富的正剧。
        </p>
      </div>
    </div>

    <div v-if="selectedScale && selectedScale !== 'custom'" class="form-group">
      <label>📚 卷/篇结构（{{ volumeCount }}卷）</label>
      <div class="volume-list">
        <div
          v-for="volume in volumeList"
          :key="volume.volume_number"
          class="volume-item"
        >
          <span class="vol-num">第{{ volume.volume_number }}卷</span>
          <input
            type="text"
            :value="volume.title"
            :placeholder="`卷${volume.volume_number}标题`"
            class="vol-title-input"
            @input="
              $emit('update-volume', {
                index: volume.volume_number - 1,
                field: 'title',
                value: $event.target.value,
              })
            "
          />
          <span class="vol-chapters">
            第{{ volume.start_chapter }}-{{ volume.end_chapter }}章
          </span>
          <div class="vol-doc-settings">
            <input
              type="text"
              :value="volume.core_positioning"
              placeholder="卷定位（纪实）"
              class="vol-field-input"
              @input="
                $emit('update-volume', {
                  index: volume.volume_number - 1,
                  field: 'core_positioning',
                  value: $event.target.value,
                })
              "
            />
            <input
              type="text"
              :value="volume.story_types"
              placeholder="案例类型"
              class="vol-field-input"
              @input="
                $emit('update-volume', {
                  index: volume.volume_number - 1,
                  field: 'story_types',
                  value: $event.target.value,
                })
              "
            />
            <input
              type="text"
              :value="volume.volume_theme"
              placeholder="卷主旨"
              class="vol-field-input"
              @input="
                $emit('update-volume', {
                  index: volume.volume_number - 1,
                  field: 'volume_theme',
                  value: $event.target.value,
                })
              "
            />
          </div>
        </div>
      </div>
      <div class="param-explain">
        <p>
          💡
          <b>卷结构：</b
          >每卷相当于一个大的故事弧。你可以修改每卷标题来引导AI的写作方向，例如"初入江湖"、"名震天下"、"巅峰对决"等。
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  selectedScale: { type: String, required: true },
  config: { type: Object, required: true },
  volumeList: { type: Array, required: true },
  volumeCount: { type: Number, default: 0 },
  estimatedWords: { type: String, default: "0" },
});

const emit = defineEmits(["update:config", "update-volume"]);

function updateConfig(patch) {
  emit("update:config", { ...props.config, ...patch });
}

function scaleFlowLabel(config) {
  if (config.long_serial_mode || config.total_chapters > 1000) {
    return "千万字长篇：硬连续性、伏笔台账、失败恢复、发布闸门";
  }
  if (config.total_chapters <= 80) {
    return "短篇/短故事：完整闭环、强情绪转折、结尾余味";
  }
  if (config.total_chapters <= 200) {
    return "中篇：三幕推进、阶段兑现、有限伏笔";
  }
  return "长篇：卷级主线、长期记忆、人物状态一致性";
}
</script>

<style scoped>
.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  color: var(--paper-white);
  margin-bottom: 8px;
  font-weight: 600;
  font-size: 14px;
  letter-spacing: 1px;
}

.form-group input[type="number"] {
  width: 100%;
  padding: 10px 14px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 14px;
  font-family: var(--font-primary);
}

.form-group input[type="number"]:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 8px rgba(212, 168, 67, 0.15);
}

.form-group small {
  display: block;
  color: var(--ink-light);
  margin-top: 4px;
  font-size: 12px;
}

.param-explain {
  margin-top: 10px;
  padding: 12px 14px;
  background: rgba(212, 168, 67, 0.05);
  border-left: 3px solid var(--gold-accent);
  border-radius: 0 6px 6px 0;
}

.param-explain p {
  margin: 6px 0;
  color: var(--paper-white);
  font-size: 13px;
  line-height: 1.7;
}

.param-explain b {
  color: var(--gold-light);
}

.volume-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
  padding: 10px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
}

.volume-item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: rgba(0, 0, 0, 0.2);
  border-radius: 4px;
}

.vol-doc-settings {
  display: flex;
  gap: 8px;
  width: 100%;
}

.vol-field-input {
  flex: 1;
  min-width: 80px;
  padding: 6px 10px;
  background: var(--bg-dark);
  border: 1px solid var(--border-gold);
  border-radius: 4px;
  color: var(--paper-white);
  font-size: 12px;
}

.vol-field-input:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.vol-field-input::placeholder {
  color: var(--ink-medium);
  font-size: 11px;
}

.vol-num {
  color: var(--cinnabar);
  font-weight: 600;
  font-size: 13px;
  white-space: nowrap;
}

.vol-title-input {
  flex: 1;
  padding: 6px 10px;
  background: var(--bg-tertiary);
  border: 1px solid var(--border-ink);
  border-radius: 3px;
  color: var(--paper-white);
  font-size: 13px;
  font-family: var(--font-primary);
}

.vol-title-input:focus {
  outline: none;
  border-color: var(--gold-accent);
}

.vol-chapters {
  color: var(--ink-light);
  font-size: 12px;
  white-space: nowrap;
}
</style>
