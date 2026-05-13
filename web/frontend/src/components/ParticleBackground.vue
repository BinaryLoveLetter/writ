<template>
  <canvas id="particles-canvas" ref="canvasRef"></canvas>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from "vue";

const canvasRef = ref(null);
let animationId = null;
let particles = [];

const COLORS = {
  gold: { r: 212, g: 168, b: 67 },
  cinnabar: { r: 194, g: 58, b: 43 },
  jade: { r: 58, g: 122, b: 82 },
};

function createParticle(canvas) {
  const rand = Math.random();
  let type = "gold";
  if (rand > 0.85) type = "cinnabar";
  else if (rand > 0.7) type = "jade";

  const size = type === "gold" ? 2 : type === "cinnabar" ? 1.5 : 1;

  return {
    x: Math.random() * canvas.width,
    y: canvas.height + Math.random() * 100,
    vx: (Math.random() - 0.3) * 0.3,
    vy: -(0.3 + Math.random() * 0.5),
    size,
    type,
    opacity: 0,
    maxOpacity: 0.2 + Math.random() * 0.3,
    fadePhase: 0,
    life: 0,
    maxLife: 400 + Math.random() * 600,
  };
}

function animate(canvas, ctx) {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i];
    p.life++;
    p.x += p.vx;
    p.y += p.vy;

    const lifeRatio = p.life / p.maxLife;
    if (lifeRatio < 0.1) {
      p.opacity = p.maxOpacity * (lifeRatio / 0.1);
    } else if (lifeRatio > 0.8) {
      p.opacity = p.maxOpacity * (1 - (lifeRatio - 0.8) / 0.2);
    } else {
      p.opacity = p.maxOpacity;
    }

    if (p.life >= p.maxLife) {
      particles[i] = createParticle(canvas);
      continue;
    }

    const c = COLORS[p.type];
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
    ctx.fillStyle = `rgba(${c.r}, ${c.g}, ${c.b}, ${p.opacity})`;
    ctx.fill();
  }

  animationId = requestAnimationFrame(() => animate(canvas, ctx));
}

function handleResize(canvas) {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
}

const prefersReducedMotion = window.matchMedia(
  "(prefers-reduced-motion: reduce)",
).matches;

onMounted(() => {
  const canvas = canvasRef.value;
  if (!canvas || prefersReducedMotion) return;

  const ctx = canvas.getContext("2d");
  handleResize(canvas);

  const count = Math.min(60, Math.floor(window.innerWidth / 25));
  for (let i = 0; i < count; i++) {
    const p = createParticle(canvas);
    p.y = Math.random() * canvas.height;
    p.life = Math.random() * p.maxLife * 0.5;
    particles.push(p);
  }

  const onResize = () => handleResize(canvas);
  window.addEventListener("resize", onResize);

  const onVisibilityChange = () => {
    if (document.hidden) {
      if (animationId) cancelAnimationFrame(animationId);
      animationId = null;
    } else if (canvas) {
      const ctx = canvas.getContext("2d");
      if (ctx) animate(canvas, ctx);
    }
  };
  document.addEventListener("visibilitychange", onVisibilityChange);

  animate(canvas, ctx);
});

onUnmounted(() => {
  if (animationId) cancelAnimationFrame(animationId);
  document.removeEventListener("visibilitychange", onVisibilityChange);
  window.removeEventListener("resize", onResize);
});
</script>

<style scoped>
#particles-canvas {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}
</style>
