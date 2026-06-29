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
      <HelpSection
        v-for="(section, idx) in sections"
        :key="idx"
        :section="section"
        :expanded="Boolean(expanded[idx])"
        @toggle="toggleSection(idx)"
      />
    </div>

    <HelpQuickLinks />
  </div>
</template>

<script setup>
import { ref } from "vue";
import HelpQuickLinks from "../components/help/HelpQuickLinks.vue";
import HelpSection from "../components/help/HelpSection.vue";
import { helpSections } from "../constants/helpSections";

const expanded = ref({});

function toggleSection(idx) {
  expanded.value[idx] = !expanded.value[idx];
}

const sections = helpSections;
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
</style>
