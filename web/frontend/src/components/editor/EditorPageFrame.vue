<template>
  <div class="editor-page">
    <EditorTopbar
      :current-chapter="currentChapter"
      :content-length="contentLength"
      @back="$emit('back')"
      @save="$emit('save')"
      @toggle-ai="$emit('toggle-ai')"
    />
    <SaveIndicator :status="saveIndicatorStatus" />

    <slot />

    <EditorMobileTabBar
      :active-tab="mobileTab"
      @update:active-tab="$emit('update:mobile-tab', $event)"
      @open-ai="$emit('open-ai')"
    />
  </div>
</template>

<script setup>
import EditorMobileTabBar from "./EditorMobileTabBar.vue";
import EditorTopbar from "./EditorTopbar.vue";
import SaveIndicator from "../SaveIndicator.vue";

defineProps({
  contentLength: { type: Number, default: 0 },
  currentChapter: { type: Object, default: null },
  mobileTab: { type: String, default: "editor" },
  saveIndicatorStatus: { type: String, default: "" },
});

defineEmits(["back", "open-ai", "save", "toggle-ai", "update:mobile-tab"]);
</script>

<style scoped>
.editor-page {
  animation: fadeIn 0.6s ease-in;
}
</style>
