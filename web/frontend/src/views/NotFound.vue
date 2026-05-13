<template>
  <div class="not-found">
    <div class="error-content gothic-card">
      <h1>404</h1>
      <h2>页面未找到</h2>
      <p>你踏入了一片虚无之地……此处无文可读，无路可走。</p>
      <button
        class="btn-gothic"
        aria-label="返回书阁"
        @click="$router.push('/')"
      >
        返回书阁
      </button>
    </div>
  </div>
</template>

<script setup></script>

<style scoped>
.not-found {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
  padding: 40px;
}

.error-content {
  text-align: center;
  padding: 60px 40px;
  max-width: 500px;
}

h1 {
  font-size: 120px;
  color: var(--cinnabar);
  margin: 0;
  line-height: 1;
  text-shadow: 0 0 40px rgba(184, 50, 40, 0.3);
}

h2 {
  color: var(--paper-white);
  margin: 10px 0 20px;
  font-size: 24px;
}

p {
  color: var(--ink-light);
  margin-bottom: 30px;
  line-height: 1.6;
}
</style>
