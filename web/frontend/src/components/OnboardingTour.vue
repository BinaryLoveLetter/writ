<template>
  <div v-if="showTour" class="tour-overlay" @click.self="handleOverlayClick">
    <div class="tour-step" :style="stepPosition">
      <button
        class="close-btn"
        title="关闭引导"
        aria-label="关闭引导"
        @click="closeTour"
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
            @click="goToStep(index)"
          ></span>
        </div>
        <div class="step-actions">
          <button
            v-if="currentStepIndex > 0"
            class="btn-gothic btn-prev"
            aria-label="上一步"
            @click="prevStep"
          >
            ← 上一步
          </button>
          <button class="btn-skip" aria-label="跳过引导" @click="closeTour">
            跳过引导
          </button>
          <button
            v-if="!isLast"
            class="btn-gothic btn-next"
            aria-label="下一步"
            @click="nextStep"
          >
            下一步 →
          </button>
          <button
            v-else
            class="btn-gothic btn-start"
            aria-label="开始创作"
            @click="finishTour"
          >
            🩸 开始创作
          </button>
        </div>
      </div>
    </div>

    <div v-if="highlightEl" class="highlight-box" :style="highlightStyle"></div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const showTour = ref(false);
const currentStepIndex = ref(0);
const highlightEl = ref(null);
const stepTop = ref("50%");
const stepLeft = ref("50%");
const hlTop = ref("0");
const hlLeft = ref("0");
const hlWidth = ref("0");
const hlHeight = ref("0");

const steps = [
  {
    title: "👋 欢迎来到天章云锦",
    description:
      "这是一个强大的AI辅助创作工具，支持百万字长篇自动生成。让我带你快速了解核心功能，只需1分钟。",
    target: null,
  },
  {
    title: "📚 创建你的第一部小说",
    description:
      "点击这里进入小说管理，创建小说并设置标题、类型。支持20万短故事到100万超长篇。",
    target: 'a[href="/novels"]',
  },
  {
    title: "📖 参考数据库",
    description:
      "上传你喜欢的网文作为参考，AI生成时会学习参考作品的风格和节奏。支持批量上传TXT文件。",
    target: 'a[href="/references"]',
  },
  {
    title: "⚙️ 配置AI助手",
    description:
      "设置API密钥，让AI帮你生成大纲和章节。支持MiniMax、DeepSeek等多家提供商。",
    target: 'a[href="/custom-api"]',
  },
  {
    title: "✍️ 创作编辑器",
    description: "在编辑器中创作，AI会实时提供续写建议、一致性检查等智能辅助。",
    target: 'a[href="/editor"]',
  },
  {
    title: "🗄️ 数据管理",
    description: "随时备份你的作品，支持自动备份和手动导出，永不丢失心血。",
    target: 'a[href="/database"]',
  },
];

const currentStep = computed(() => steps[currentStepIndex.value]);
const isLast = computed(() => currentStepIndex.value === steps.length - 1);

const stepPosition = computed(() => ({
  top: stepTop.value,
  left: stepLeft.value,
  transform: stepTop.value === "50%" ? "translate(-50%, -50%)" : "none",
}));

const highlightStyle = computed(() => ({
  top: `${hlTop.value}px`,
  left: `${hlLeft.value}px`,
  width: `${hlWidth.value}px`,
  height: `${hlHeight.value}px`,
}));

function updatePosition() {
  const target = currentStep.value.target;
  if (!target) {
    stepTop.value = "50%";
    stepLeft.value = "50%";
    highlightEl.value = null;
    return;
  }

  const element = document.querySelector(target);
  if (!element) {
    stepTop.value = "50%";
    stepLeft.value = "50%";
    highlightEl.value = null;
    return;
  }

  const rect = element.getBoundingClientRect();
  highlightEl.value = true;
  hlTop.value = rect.top - 5;
  hlLeft.value = rect.left - 5;
  hlWidth.value = rect.width + 10;
  hlHeight.value = rect.height + 10;

  const stepWidth = 400;
  const viewH = window.innerHeight;
  const viewW = window.innerWidth;

  let top = rect.bottom + 16;
  let left = rect.left;

  if (top + 250 > viewH) {
    top = rect.top - 260;
    if (top < 10) top = 10;
  }

  if (left + stepWidth > viewW) {
    left = viewW - stepWidth - 20;
  }
  if (left < 20) left = 20;

  stepTop.value = `${top}px`;
  stepLeft.value = `${left}px`;
}

watch(currentStepIndex, () => {
  nextTick(() => updatePosition());
});

onMounted(() => {
  const hasVisited = localStorage.getItem("has_visited");
  if (!hasVisited) {
    setTimeout(() => {
      showTour.value = true;
      nextTick(() => updatePosition());
    }, 800);
  }
});

function nextStep() {
  if (currentStepIndex.value < steps.length - 1) {
    currentStepIndex.value++;
  }
}

function prevStep() {
  if (currentStepIndex.value > 0) {
    currentStepIndex.value--;
  }
}

function goToStep(index) {
  if (index >= 0 && index < steps.length) {
    currentStepIndex.value = index;
  }
}

function closeTour() {
  showTour.value = false;
  localStorage.setItem("has_visited", "true");
}

function finishTour() {
  showTour.value = false;
  localStorage.setItem("has_visited", "true");
  router.push("/novels");
}

function handleOverlayClick() {
  showTour.value = false;
}
</script>

<style scoped>
.tour-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.75);
  z-index: 9999;
  animation: fadeIn 0.3s ease-in;
}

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

.highlight-box {
  position: absolute;
  border: 3px solid #dc143c;
  border-radius: 8px;
  box-shadow: 0 0 20px rgba(220, 20, 60, 0.5);
  animation: hlPulse 1.5s ease-in-out infinite;
  pointer-events: none;
  transition: all 0.3s ease;
}

@keyframes hlPulse {
  0%,
  100% {
    box-shadow: 0 0 15px rgba(220, 20, 60, 0.4);
  }
  50% {
    box-shadow: 0 0 25px rgba(220, 20, 60, 0.7);
  }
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
