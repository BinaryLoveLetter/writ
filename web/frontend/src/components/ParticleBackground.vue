<template>
  <div id="particles-container">
    <div 
      v-for="particle in particles" 
      :key="particle.id"
      class="particle"
      :class="particle.type"
      :style="{
        left: particle.x + '%',
        animationDelay: particle.delay + 's',
        animationDuration: particle.duration + 's'
      }"
    ></div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const particles = ref([])

onMounted(() => {
  for (let i = 0; i < 60; i++) {
    const rand = Math.random()
    let type = 'gold'
    if (rand > 0.85) type = 'cinnabar'
    else if (rand > 0.7) type = 'jade'

    particles.value.push({
      id: i,
      x: Math.random() * 100,
      delay: Math.random() * 20,
      duration: 12 + Math.random() * 15,
      type
    })
  }
})
</script>

<style scoped>
.particle {
  position: absolute;
  border-radius: 50%;
  opacity: 0;
  animation: inkFloat 25s infinite;
}

.particle.gold {
  width: 2px;
  height: 2px;
  background: radial-gradient(circle, var(--gold-accent), transparent);
}

.particle.cinnabar {
  width: 1.5px;
  height: 1.5px;
  background: radial-gradient(circle, var(--cinnabar), transparent);
}

.particle.jade {
  width: 1px;
  height: 1px;
  background: radial-gradient(circle, var(--jade-green), transparent);
}

@keyframes inkFloat {
  0% { transform: translateY(100vh) translateX(0) scale(1); opacity: 0; }
  5% { opacity: 0.5; }
  50% { opacity: 0.3; }
  95% { opacity: 0.1; }
  100% { transform: translateY(-100px) translateX(60px) scale(0.2); opacity: 0; }
}
</style>
