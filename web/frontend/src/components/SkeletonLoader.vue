<template>
  <div class="skeleton-container" :style="{ width, height }">
    <div class="skeleton-animation"></div>
  </div>
</template>

<script setup>
defineProps({
  width: {
    type: String,
    default: '100%'
  },
  height: {
    type: String,
    default: '20px'
  }
})
</script>

<style scoped>
.skeleton-container {
  background: linear-gradient(90deg, 
    var(--bg-tertiary) 25%, 
    var(--border-shadow) 50%, 
    var(--bg-tertiary) 75%);
  background-size: 200% 100%;
  border-radius: 4px;
  overflow: hidden;
}

.skeleton-animation {
  width: 100%;
  height: 100%;
  animation: skeleton-loading 1.5s infinite;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}
</style>
