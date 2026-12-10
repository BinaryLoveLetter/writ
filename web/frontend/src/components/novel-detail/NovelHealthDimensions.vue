<template>
  <div class="health-dimensions">
    <div class="dim-item">
      <span class="dim-label">📊 进度</span>
      <span class="dim-value">
        {{ healthData.progress?.progress_pct ?? 0 }}%
      </span>
      <span class="dim-detail">
        {{ healthData.progress?.written_chapters ?? 0 }}/{{
          healthData.progress?.total_target ?? 0
        }}章 · 均字{{ healthData.progress?.avg_words_per_chapter ?? 0 }}
      </span>
      <span class="dim-badge" :class="healthData.progress?.word_health">
        {{ healthData.progress?.word_health ?? "未知" }}
      </span>
    </div>
    <div class="dim-item">
      <span class="dim-label">👥 角色</span>
      <span class="dim-value">
        {{ healthData.characters?.active ?? 0 }}/{{
          healthData.characters?.total ?? 0
        }}活跃
      </span>
    </div>
    <div class="dim-item">
      <span class="dim-label">🎭 伏笔</span>
      <span class="dim-value">
        {{ healthData.foreshadowing?.planted ?? 0 }}埋 /
        {{ healthData.foreshadowing?.resolved ?? 0 }}收
      </span>
      <span class="dim-badge" :class="healthData.foreshadowing?.health">
        {{ healthData.foreshadowing?.health ?? "未知" }}
      </span>
      <span v-if="healthData.foreshadowing?.overdue > 0" class="dim-warn">
        ⚠️ {{ healthData.foreshadowing.overdue }}逾期
      </span>
    </div>
    <div class="dim-item">
      <span class="dim-label">✅ 质量</span>
      <span class="dim-value">
        {{ healthData.quality?.avg_score || "未检测" }}
      </span>
      <span class="dim-badge" :class="healthData.quality?.trend">
        {{ healthData.quality?.trend ?? "稳定" }}
      </span>
    </div>
    <div class="dim-item">
      <span class="dim-label">🎵 节奏</span>
      <span class="dim-value">
        钩子{{ healthData.rhythm?.hook_rate ?? 0 }}% · 冲突{{
          healthData.rhythm?.conflict_rate ?? 0
        }}%
      </span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  healthData: { type: Object, required: true },
});
</script>

<style scoped>
.health-dimensions {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.dim-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: rgba(0, 0, 0, 0.15);
  border-radius: 4px;
  font-size: 13px;
}

.dim-label {
  color: var(--paper-white);
  font-weight: 600;
  min-width: 60px;
}

.dim-value {
  color: var(--gold-light);
}

.dim-detail {
  color: var(--ink-light);
  font-size: 12px;
}

.dim-badge {
  font-size: 11px;
  padding: 1px 8px;
  border-radius: 10px;
  font-weight: 600;
}

.dim-badge.优秀,
.dim-badge.健康,
.dim-badge.上升 {
  background: rgba(76, 175, 80, 0.2);
  color: #81c784;
}

.dim-badge.良好,
.dim-badge.稳定 {
  background: rgba(212, 168, 67, 0.2);
  color: var(--gold-light);
}

.dim-badge.不足,
.dim-badge.警告,
.dim-badge.下降 {
  background: rgba(255, 193, 7, 0.2);
  color: #ffc107;
}

.dim-badge.危险 {
  background: rgba(244, 67, 54, 0.2);
  color: #ef5350;
}

.dim-warn {
  color: #ffc107;
  font-size: 12px;
}
</style>
