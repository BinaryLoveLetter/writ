<template>
  <div class="tour-step" :style="stepPosition">
    <button
      class="close-btn"
      title="关闭引导"
      aria-label="关闭引导"
      @click="$emit('close')"
    >
      ×
    </button>
    <div class="step-content">
      <h3>{{ currentStep.title }}</h3>
      <p>{{ currentStep.description }}</p>
    </div>
    <div class="step-footer">
      <div class="step-dots">
        <span
          v-for="(_, index) in steps"
          :key="index"
          class="dot"
          :class="{
            active: index === currentStepIndex,
            done: index < currentStepIndex,
          }"
          @click="$emit('go-to-step', index)"
        ></span>
      </div>
      <div class="step-actions">
        <button
          v-if="currentStepIndex > 0"
          class="btn-gothic btn-prev"
          aria-label="上一步"
          @click="$emit('prev')"
        >
          ← 上一步
        </button>
        <button class="btn-skip" aria-label="跳过引导" @click="$emit('close')">
          跳过引导
        </button>
        <button
          v-if="!isLast"
          class="btn-gothic btn-next"
          aria-label="下一步"
          @click="$emit('next')"
        >
          下一步 →
        </button>
        <button
          v-else
          class="btn-gothic btn-start"
          aria-label="开始创作"
          @click="$emit('finish')"
        >
          🩸 开始创作
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  currentStep: {
    type: Object,
    required: true,
  },
  currentStepIndex: {
    type: Number,
    required: true,
  },
  isLast: {
    type: Boolean,
    default: false,
  },
  stepPosition: {
    type: Object,
    required: true,
  },
  steps: {
    type: Array,
    required: true,
  },
});

defineEmits(["close", "finish", "go-to-step", "next", "prev"]);
</script>

<style scoped>
.tour-step {
  position: absolute;
  background: linear-gradient(135deg, #1a0a0a, #2d1111);
  border: 2px solid var(--cinnabar, #8b0000);
  border-radius: 12px;
  padding: 0;
  max-width: 420px;
  width: 90%;
  box-shadow:
    0 0 30px rgba(139, 0, 0, 0.5),
    0 10px 40px rgba(0, 0, 0, 0.6);
  animation: slideIn 0.3s ease-out;
  overflow: hidden;
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.close-btn {
  position: absolute;
  top: 12px;
  right: 12px;
  background: none;
  border: none;
  color: #666;
  font-size: 24px;
  cursor: pointer;
  line-height: 1;
  padding: 4px 8px;
  border-radius: 4px;
  transition: all 0.2s;
  z-index: 1;
}

.close-btn:hover {
  color: #ff4444;
  background: rgba(255, 0, 0, 0.1);
}

.step-content {
  padding: 24px 24px 16px;
}

.step-content h3 {
  color: var(--cinnabar, #8b0000);
  font-size: 18px;
  margin: 0 0 10px;
  padding-right: 30px;
}

.step-content p {
  color: #999;
  font-size: 14px;
  line-height: 1.7;
  margin: 0;
}

.step-footer {
  padding: 16px 24px 20px;
  border-top: 1px solid rgba(139, 0, 0, 0.3);
}

.step-dots {
  display: flex;
  gap: 8px;
  justify-content: center;
  margin-bottom: 16px;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #333;
  cursor: pointer;
  transition: all 0.2s;
}

.dot:hover {
  background: #666;
}

.dot.active {
  background: #8b0000;
  box-shadow: 0 0 8px rgba(139, 0, 0, 0.6);
}

.dot.done {
  background: #4a4a4a;
}

.step-actions {
  display: flex;
  gap: 8px;
  justify-content: center;
  align-items: center;
  flex-wrap: wrap;
}

.btn-gothic {
  padding: 8px 18px;
  background: #2d1111;
  border: 1px solid #8b0000;
  border-radius: 6px;
  color: #ccc;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-gothic:hover {
  background: #8b0000;
  color: #fff;
}

.btn-next,
.btn-start {
  background: #8b0000;
  color: #fff;
  border-color: #8b0000;
}

.btn-next:hover,
.btn-start:hover {
  background: #b30000;
}

.btn-start {
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    box-shadow: 0 0 0 0 rgba(139, 0, 0, 0.4);
  }
  50% {
    box-shadow: 0 0 0 8px rgba(139, 0, 0, 0);
  }
}

.btn-prev {
  background: transparent;
  border-color: #444;
  color: #888;
}

.btn-prev:hover {
  border-color: #666;
  color: #ccc;
  background: transparent;
}

.btn-skip {
  background: transparent;
  border: 1px solid #333;
  color: #666;
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.2s;
}

.btn-skip:hover {
  border-color: #888;
  color: #aaa;
}

@media (max-width: 768px) {
  .tour-step {
    max-width: 95%;
  }

  .step-actions {
    flex-direction: column;
  }

  .btn-gothic,
  .btn-skip {
    width: 100%;
    text-align: center;
  }
}
</style>
