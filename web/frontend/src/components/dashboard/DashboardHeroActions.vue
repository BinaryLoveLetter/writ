<template>
  <div>
    <div class="dash-hero">
      <div class="hero-bg"></div>
      <div class="hero-content">
        <div class="hero-ornament-left">❋ ❋ ❋</div>
        <h1 class="hero-title gold-text">墨 韵 阁</h1>
        <div class="hero-ornament-right">❋ ❋ ❋</div>
      </div>
      <p class="hero-subtitle">AI驱动的网文创作平台 · 以墨为骨，以韵为魂</p>
      <div class="hero-divider">
        <span class="hd-line"></span>
        <span class="hd-diamond">◆</span>
        <span class="hd-diamond-sm">◇</span>
        <span class="hd-diamond">◆</span>
        <span class="hd-line"></span>
      </div>
    </div>

    <DashboardQuickActions
      @navigate="$emit('navigate', $event)"
      @open-quick-generate="$emit('open-quick-generate')"
      @preview-example="$emit('preview-example')"
    />
  </div>
</template>

<script setup>
import DashboardQuickActions from "./DashboardQuickActions.vue";

defineEmits(["navigate", "open-quick-generate", "preview-example"]);
</script>

<style scoped>
.dash-hero {
  position: relative;
  text-align: center;
  padding: 40px 20px 30px;
  margin-bottom: 24px;
  overflow: hidden;
  border-radius: 8px;
  border: 1px solid var(--border-gold);
  background: linear-gradient(160deg, var(--bg-secondary), var(--bg-tertiary));
}

.hero-bg {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(
      ellipse at 20% 50%,
      rgba(212, 168, 67, 0.08) 0%,
      transparent 50%
    ),
    radial-gradient(
      ellipse at 80% 50%,
      rgba(194, 58, 43, 0.06) 0%,
      transparent 50%
    ),
    radial-gradient(
      ellipse at 50% 0%,
      rgba(212, 168, 67, 0.05) 0%,
      transparent 60%
    );
  pointer-events: none;
}

.dash-hero::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--gold-dark),
    var(--gold-accent),
    var(--gold-shimmer),
    var(--gold-accent),
    var(--gold-dark),
    transparent
  );
}

.dash-hero::after {
  content: "";
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--cinnabar-dark),
    var(--cinnabar),
    var(--cinnabar-dark),
    transparent
  );
  opacity: 0.5;
}

.hero-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  position: relative;
  z-index: 1;
}

.hero-title {
  font-size: 48px;
  font-weight: 900;
  letter-spacing: 16px;
  margin: 0;
  position: relative;
}

.hero-ornament-left,
.hero-ornament-right {
  color: var(--gold-dark);
  font-size: 10px;
  letter-spacing: 4px;
  opacity: 0.4;
}

.hero-subtitle {
  color: var(--ink-light);
  font-size: 14px;
  margin: 12px 0 0;
  letter-spacing: 3px;
  position: relative;
  z-index: 1;
}

.hero-divider {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
  position: relative;
  z-index: 1;
}

.hd-line {
  width: 60px;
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

.hd-diamond-sm {
  color: var(--gold-dark);
  font-size: 8px;
}

@media (max-width: 768px) {
  .hero-title {
    font-size: 36px;
    letter-spacing: 10px;
  }

  .hero-ornament-left,
  .hero-ornament-right {
    display: none;
  }
}
</style>
