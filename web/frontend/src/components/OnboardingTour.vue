<template>
  <div v-if="showTour" class="tour-overlay" @click.self="handleOverlayClick">
    <OnboardingTourStepCard
      :current-step="currentStep"
      :current-step-index="currentStepIndex"
      :is-last="isLast"
      :step-position="stepPosition"
      :steps="steps"
      @close="closeTour"
      @finish="finishTour"
      @go-to-step="goToStep"
      @next="nextStep"
      @prev="prevStep"
    />

    <div v-if="highlightEl" class="highlight-box" :style="highlightStyle"></div>
  </div>
</template>

<script setup>
import { useRouter } from "vue-router";
import { useOnboardingTour } from "../composables/useOnboardingTour";
import OnboardingTourStepCard from "./OnboardingTourStepCard.vue";

const router = useRouter();
const {
  showTour,
  currentStepIndex,
  highlightEl,
  steps,
  currentStep,
  isLast,
  stepPosition,
  highlightStyle,
  nextStep,
  prevStep,
  goToStep,
  closeTour,
  finishTour,
  handleOverlayClick,
} = useOnboardingTour(router);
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
}
</style>
