import { computed, nextTick, onMounted, ref, watch } from "vue";
import { ONBOARDING_TOUR_STEPS } from "../constants/onboardingTourSteps";

export function useOnboardingTour(router) {
  const showTour = ref(false);
  const currentStepIndex = ref(0);
  const highlightEl = ref(null);
  const stepTop = ref("50%");
  const stepLeft = ref("50%");
  const hlTop = ref("0");
  const hlLeft = ref("0");
  const hlWidth = ref("0");
  const hlHeight = ref("0");
  const steps = ONBOARDING_TOUR_STEPS;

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

  function resetPosition() {
    stepTop.value = "50%";
    stepLeft.value = "50%";
    highlightEl.value = null;
  }

  function updatePosition() {
    const target = currentStep.value.target;
    if (!target) {
      resetPosition();
      return;
    }

    const element = document.querySelector(target);
    if (!element) {
      resetPosition();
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

  function markVisited() {
    localStorage.setItem("has_visited", "true");
  }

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
    markVisited();
  }

  function finishTour() {
    showTour.value = false;
    markVisited();
    router.push("/novels");
  }

  function handleOverlayClick() {
    showTour.value = false;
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

  return {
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
  };
}
