<template>
  <div class="sidebar-logo">
    <div class="logo-seal-wrapper">
      <div class="logo-seal">墨</div>
      <div class="seal-glow"></div>
    </div>
    <div class="logo-text gold-text">墨韵阁</div>
    <div class="logo-subtitle">御殿金銮</div>
    <div class="logo-divider">
      <span class="divider-line"></span>
      <span class="divider-diamond">◆</span>
      <span class="divider-line"></span>
    </div>
  </div>
</template>

<style scoped>
.sidebar-logo {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin: 12px 0 8px;
  width: 100%;
}

.logo-seal-wrapper {
  position: relative;
  margin-bottom: 6px;
}

.logo-seal {
  width: 52px;
  height: 52px;
  border: 2px solid var(--cinnabar);
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  color: var(--cinnabar-light);
  font-weight: 900;
  font-family: "Noto Serif SC", serif;
  background: linear-gradient(
    135deg,
    rgba(194, 58, 43, 0.12),
    rgba(194, 58, 43, 0.04)
  );
  position: relative;
  z-index: 1;
  animation: sealPulse 4s ease-in-out infinite;
}

.seal-glow {
  position: absolute;
  top: -4px;
  left: -4px;
  right: -4px;
  bottom: -4px;
  border: 1px solid rgba(194, 58, 43, 0.15);
  border-radius: 8px;
  animation: sealPulse 4s ease-in-out infinite;
  animation-delay: 0.5s;
}

@keyframes sealPulse {
  0%,
  100% {
    box-shadow: 0 0 8px rgba(194, 58, 43, 0.15);
    opacity: 0.6;
  }
  50% {
    box-shadow:
      0 0 24px rgba(194, 58, 43, 0.4),
      0 0 48px rgba(194, 58, 43, 0.1);
    opacity: 1;
  }
}

.logo-text {
  font-size: 14px;
  margin-top: 4px;
  letter-spacing: 4px;
  font-weight: 700;
}

.logo-subtitle {
  font-size: 9px;
  color: var(--gold-dark);
  letter-spacing: 2px;
  margin-top: 2px;
  opacity: 0.6;
}

.logo-divider {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 10px;
  width: 80%;
}

.divider-line {
  flex: 1;
  height: 1px;
  background: linear-gradient(
    90deg,
    transparent,
    var(--border-gold),
    transparent
  );
}

.divider-diamond {
  color: var(--gold-accent);
  font-size: 8px;
  text-shadow: 0 0 6px rgba(212, 168, 67, 0.4);
}

@media (max-width: 768px) {
  .logo-text,
  .logo-subtitle,
  .logo-divider {
    display: none;
  }

  .logo-seal {
    width: 40px;
    height: 40px;
    font-size: 20px;
  }
}
</style>
