import { ref } from "vue";
import axios from "../utils/axios";
import {
  checklistCheckPayload,
  checklistGeneratePayload,
  checklistResponseData,
  readerSimulationResult,
} from "../utils/editorReaderTools";
import { showToast } from "../utils/toast";

export function useEditorReaderTools({ novelId, currentChapter, content }) {
  const readerResult = ref(null);
  const readerLoading = ref(false);
  const isSpeaking = ref(false);
  const speechRate = ref(1.0);
  const moodImageUrl = ref("");
  const writingChecklist = ref([]);
  const checklistReport = ref(null);

  async function loadReaderSim() {
    if (!novelId.value || !currentChapter.value) {
      showToast("请先选择章节", "warning");
      return;
    }
    readerLoading.value = true;
    try {
      const chNum = currentChapter.value.chapter_number;
      const res = await axios.post(
        `/novels/${novelId.value}/reader-simulation/${chNum}`,
      );
      readerResult.value = readerSimulationResult(res.data);
      showToast("读者模拟完成", "success");
    } catch {
      showToast("读者模拟失败", "error");
    } finally {
      readerLoading.value = false;
    }
  }

  function toggleSpeech() {
    if (!window.speechSynthesis) {
      showToast("浏览器不支持语音合成", "warning");
      return;
    }
    if (isSpeaking.value) {
      window.speechSynthesis.cancel();
      isSpeaking.value = false;
      return;
    }
    if (!content.value || !content.value.trim()) {
      showToast("没有可朗读的内容", "warning");
      return;
    }
    const text = content.value.trim();
    const paragraphs = text.split(/\n+/).filter((p) => p.trim());
    let currentIndex = 0;

    function speakNext() {
      if (currentIndex >= paragraphs.length) {
        isSpeaking.value = false;
        return;
      }
      const utterance = new SpeechSynthesisUtterance(paragraphs[currentIndex]);
      utterance.lang = "zh-CN";
      utterance.rate = speechRate.value;
      utterance.pitch = 1.0;

      const voices = window.speechSynthesis.getVoices();
      if (voices.length === 0) {
        window.speechSynthesis.onvoiceschanged = () => {
          const v = window.speechSynthesis.getVoices();
          const zhV = v.find((voice) => voice.lang.startsWith("zh"));
          if (zhV) utterance.voice = zhV;
          window.speechSynthesis.speak(utterance);
        };
        return;
      }
      const zhVoice = voices.find((v) => v.lang.startsWith("zh"));
      if (zhVoice) {
        utterance.voice = zhVoice;
      }

      utterance.onend = () => {
        currentIndex++;
        speakNext();
      };
      utterance.onerror = () => {
        isSpeaking.value = false;
        showToast("语音朗读出错", "warning");
      };

      window.speechSynthesis.speak(utterance);
    }

    isSpeaking.value = true;
    speakNext();
  }

  function generateMoodImage() {
    if (!content.value || content.value.trim().length < 50) {
      showToast("内容太少，无法生成氛围配图", "warning");
      return;
    }

    const text = content.value.trim();
    let seed = 0;
    for (let i = 0; i < text.length; i++) {
      seed = ((seed << 5) - seed + text.charCodeAt(i)) | 0;
    }
    seed = Math.abs(seed);

    const moodKeywords = {
      dark: ["黑暗", "阴影", "夜晚", "深渊", "恐惧", "死亡", "血", "魔"],
      nature: ["森林", "山", "河", "湖", "海", "花", "草", "树", "风", "雨"],
      fire: ["火", "战", "剑", "血", "怒", "烈", "焰", "爆"],
      calm: ["宁静", "平静", "月光", "星辰", "清晨", "安详", "温柔"],
      city: ["城", "街", "楼", "市", "铺", "门", "墙"],
    };

    let moodSeed = seed;
    for (const [mood, keywords] of Object.entries(moodKeywords)) {
      if (keywords.some((kw) => text.includes(kw))) {
        moodSeed = seed + Object.keys(moodKeywords).indexOf(mood) * 1000;
        break;
      }
    }

    const chNum = currentChapter.value?.chapter_number || 1;
    const finalSeed = moodSeed + chNum * 7;

    moodImageUrl.value = `https://picsum.photos/seed/${finalSeed}/800/400`;
    showToast("氛围配图已生成", "success");
  }

  async function generateChecklist() {
    if (!novelId.value) {
      showToast("请先选择小说", "warning");
      return;
    }
    try {
      const chNum = currentChapter.value?.chapter_number || 1;
      const res = await axios.post(
        "/generator/checklist/generate",
        checklistGeneratePayload(novelId.value, chNum),
      );
      if (res.data.success) {
        writingChecklist.value =
          checklistResponseData(res.data).checklist || [];
        checklistReport.value = null;
        showToast(`生成了${writingChecklist.value.length}条检查项`, "success");
      }
    } catch (e) {
      console.error("Checklist生成失败:", e);
      showToast("Checklist生成失败", "error");
    }
  }

  async function checkChecklist() {
    if (!novelId.value) {
      showToast("请先选择小说", "warning");
      return;
    }
    try {
      const chNum = currentChapter.value?.chapter_number || 1;
      const res = await axios.post(
        "/generator/checklist/check",
        checklistCheckPayload(novelId.value, chNum, writingChecklist.value),
      );
      if (res.data.success) {
        const checkData = checklistResponseData(res.data);
        writingChecklist.value = checkData.checklist || [];
        checklistReport.value = checkData.report || null;
        showToast("Checklist检查完成", "success");
      }
    } catch (e) {
      console.error("Checklist检查失败:", e);
      showToast("Checklist检查失败", "error");
    }
  }

  return {
    readerResult,
    readerLoading,
    isSpeaking,
    moodImageUrl,
    writingChecklist,
    checklistReport,
    loadReaderSim,
    toggleSpeech,
    generateMoodImage,
    generateChecklist,
    checkChecklist,
  };
}
