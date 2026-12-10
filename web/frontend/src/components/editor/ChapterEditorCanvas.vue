<template>
  <main class="editor-main">
    <div class="editor-container gothic-card">
      <div v-if="currentChapter" class="chapter-title-input">
        <input
          :value="title"
          placeholder="章节标题"
          class="title-input"
          data-testid="chapter-title"
          @input="$emit('update:title', $event.target.value)"
        />
      </div>
      <textarea
        :value="content"
        class="editor-textarea"
        data-testid="chapter-editor"
        placeholder="在这里开始您的创作...&#10;&#10;让文字流淌，让故事诞生... 🩸"
        @input="$emit('update:content', $event.target.value)"
        @keydown="$emit('editor-keydown', $event)"
      ></textarea>

      <div
        v-if="moodImageUrl"
        class="mood-image-overlay"
        @click="$emit('close-mood-image')"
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
</template>

<script setup>
defineProps({
  currentChapter: { type: Object, default: null },
  title: { type: String, default: "" },
  content: { type: String, default: "" },
  moodImageUrl: { type: String, default: "" },
  paragraphs: { type: Number, default: 0 },
});

defineEmits([
  "update:title",
  "update:content",
  "editor-keydown",
  "close-mood-image",
]);
</script>

<style scoped>
.editor-main {
  min-width: 0;
}

.editor-container {
  min-height: 700px;
  display: flex;
  flex-direction: column;
  padding: 16px;
  position: relative;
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
  font-weight: 600;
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
  padding: 20px;
  background: var(--bg-secondary);
  border: 2px solid var(--border-gold);
  border-radius: 6px;
  color: var(--paper-white);
  font-size: 16px;
  line-height: 1.8;
  font-family: var(--font-primary);
  resize: none;
}

.editor-textarea:focus {
  outline: none;
  border-color: var(--gold-accent);
  box-shadow: 0 0 15px rgba(212, 168, 67, 0.15);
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

.editor-stats {
  display: flex;
  gap: 20px;
  padding: 10px 0;
  color: var(--ink-light);
  font-size: 14px;
  border-top: 1px solid var(--border-ink);
  margin-top: 10px;
}
</style>
