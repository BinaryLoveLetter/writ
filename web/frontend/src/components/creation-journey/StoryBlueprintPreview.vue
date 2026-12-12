<template>
  <section
    class="blueprint-preview gothic-card"
    data-testid="story-blueprint-preview"
  >
    <header>
      <div>
        <h3>AI 故事构思预览</h3>
        <p>请检查世界观、人物、分卷和大纲，确认后才会写入作品。</p>
      </div>
      <span>{{ summaryText }}</span>
    </header>

    <div class="blueprint-grid">
      <section>
        <h4>世界观梳理</h4>
        <p>{{ worldview.summary || "暂无世界观摘要" }}</p>
        <ul>
          <li v-for="rule in worldview.core_rules" :key="rule">
            规则：{{ rule }}
          </li>
          <li v-if="worldview.power_system">
            力量体系：{{ worldview.power_system }}
          </li>
          <li v-for="faction in worldview.factions" :key="faction">
            势力：{{ faction }}
          </li>
          <li v-for="constraint in worldview.constraints" :key="constraint">
            约束：{{ constraint }}
          </li>
          <li v-for="addition in worldview.proposed_additions" :key="addition">
            建议补充：{{ addition }}
          </li>
        </ul>
      </section>

      <section>
        <h4>人物构思</h4>
        <article v-for="character in characters" :key="character.name">
          <strong>{{ character.name }}</strong>
          <span>{{ roleLabel(character.role) }}</span>
          <p>
            {{ character.personality || character.background || "暂无简介" }}
          </p>
          <small v-if="character.deep_obsession">
            深层执念：{{ character.deep_obsession }}
          </small>
        </article>
      </section>

      <section>
        <h4>分卷与主线</h4>
        <article v-for="volume in volumes" :key="volume.volume_number">
          <strong>第 {{ volume.volume_number }} 卷 {{ volume.title }}</strong>
          <span>第 {{ volume.start_chapter }}-{{ volume.end_chapter }} 章</span>
          <p>{{ volume.summary || volume.outline }}</p>
        </article>
        <article v-for="arc in storyArcs" :key="arc.arc_name">
          <strong>{{ arc.arc_name }}</strong>
          <p>{{ arc.description }}</p>
        </article>
      </section>
    </div>

    <details v-if="chapterOutlines.length" class="outline-review">
      <summary>查看 {{ chapterOutlines.length }} 章大纲</summary>
      <article v-for="outline in chapterOutlines" :key="outline.chapter_number">
        <strong>#{{ outline.chapter_number }} {{ outline.title }}</strong>
        <p>{{ outline.outline }}</p>
      </article>
    </details>

    <footer>
      <button
        type="button"
        class="btn-gothic"
        data-testid="story-blueprint-discard"
        :disabled="applying"
        @click="$emit('discard')"
      >
        放弃草稿
      </button>
      <button
        type="button"
        class="btn-gothic btn-primary"
        data-testid="story-blueprint-apply"
        :disabled="applying"
        @click="$emit('apply')"
      >
        {{ applying ? "应用中..." : "确认并应用" }}
      </button>
    </footer>
  </section>
</template>

<script setup>
import { computed } from "vue";

const props = defineProps({
  preview: { type: Object, required: true },
  applying: { type: Boolean, default: false },
});

defineEmits(["apply", "discard"]);

const blueprint = computed(() => props.preview?.blueprint || {});
const worldview = computed(() => blueprint.value.worldview || {});
const characters = computed(() => blueprint.value.characters || []);
const volumes = computed(() => blueprint.value.volumes || []);
const storyArcs = computed(() => blueprint.value.story_arcs || []);
const chapterOutlines = computed(() => blueprint.value.chapter_outlines || []);
const summaryText = computed(() => {
  const summary = props.preview?.summary || {};
  return `人物 ${summary.characters_proposed || 0} · 分卷 ${summary.volumes_proposed || 0} · 大纲 ${summary.chapter_outlines_proposed || 0}`;
});

function roleLabel(role) {
  return (
    {
      protagonist: "主角",
      supporting: "配角",
      antagonist: "对手",
    }[role] ||
    role ||
    "人物"
  );
}
</script>

<style scoped>
.blueprint-preview {
  margin-bottom: 12px;
  padding: 14px;
}

header,
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

header p {
  margin: 3px 0 0;
  color: var(--ink-light);
  font-size: 12px;
}

.blueprint-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin: 12px 0;
}

.blueprint-grid section,
.blueprint-grid article,
.outline-review article {
  padding: 9px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
}

.blueprint-grid h4 {
  margin: 0 0 8px;
  color: var(--gold-light);
}

.blueprint-grid p,
.outline-review p {
  margin: 5px 0 0;
  color: var(--ink-light);
  line-height: 1.55;
}

.blueprint-grid ul {
  margin: 8px 0 0;
  padding-left: 18px;
  color: var(--ink-light);
}

.blueprint-grid article + article {
  margin-top: 7px;
}

.blueprint-grid article span {
  margin-left: 6px;
  color: var(--gold-light);
  font-size: 11px;
}

.outline-review article + article {
  margin-top: 7px;
}

footer {
  justify-content: flex-end;
}

@media (max-width: 900px) {
  .blueprint-grid {
    grid-template-columns: 1fr;
  }
}
</style>
