<template>
  <div class="empty-state-gothic">
    <div class="empty-icon">{{ icon }}</div>
    <h3>{{ title }}</h3>
    <p>{{ description }}</p>
    <button v-if="actionText" class="btn-gothic btn-action" @click="$emit('action')">
      {{ actionText }}
    </button>
  </div>
</template>

<script setup>
defineProps({
  icon: {
    type: String,
    default: '💀'
  },
  title: {
    type: String,
    required: true
  },
  description: {
    type: String,
    required: true
  },
  actionText: {
    type: String,
    default: ''
  }
})

defineEmits(['action'])
</script>

<style scoped>
.empty-state-gothic {
  text-align: center;
  padding: 60px 20px;
  color: var(--bone-gray);
  animation: fadeIn 0.6s ease-in;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 20px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.empty-state-gothic h3 {
  color: var(--bone-white);
  font-size: 24px;
  margin-bottom: 12px;
  font-family: var(--font-gothic);
}

.empty-state-gothic p {
  color: var(--bone-dark);
  font-size: 16px;
  margin-bottom: 24px;
  line-height: 1.6;
}

.btn-action {
  margin-top: 10px;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(139, 0, 0, 0.4); }
  50% { box-shadow: 0 0 0 10px rgba(139, 0, 0, 0); }
}

@media (max-width: 768px) {
  .empty-state-gothic {
    padding: 40px 15px;
  }
  
  .empty-icon {
    font-size: 48px;
  }
  
  .empty-state-gothic h3 {
    font-size: 20px;
  }
  
  .empty-state-gothic p {
    font-size: 14px;
  }
}
</style>
