import { ref } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";

export function useEditorChapterOrder(chapterList) {
  const dragIndex = ref(-1);
  const dragOverIndex = ref(-1);

  function resetDragState() {
    dragIndex.value = -1;
    dragOverIndex.value = -1;
  }

  function onDragStart(e, index) {
    dragIndex.value = index;
    e.dataTransfer.effectAllowed = "move";
  }

  function onDragOver(e, index) {
    e.dataTransfer.dropEffect = "move";
    dragOverIndex.value = index;
  }

  function onDragLeave() {
    dragOverIndex.value = -1;
  }

  function onDrop(e, index) {
    e.preventDefault();
    const from = dragIndex.value;
    const to = index;
    if (from === to || from < 0) {
      resetDragState();
      return;
    }

    const item = chapterList.value.splice(from, 1)[0];
    chapterList.value.splice(to, 0, item);

    chapterList.value.forEach((ch, i) => {
      ch.chapter_number = i + 1;
    });

    resetDragState();
    saveChapterOrder();
  }

  function onDragEnd() {
    resetDragState();
  }

  async function saveChapterOrder() {
    try {
      const orders = chapterList.value.map((ch, i) => ({
        id: ch.id,
        chapter_number: i + 1,
      }));
      await axios.put("/chapters/reorder", { orders }, { silent: true });
    } catch (e) {
      console.error("章节排序保存失败:", e);
      showToast("章节排序保存失败", "warning");
    }
  }

  return {
    dragIndex,
    dragOverIndex,
    onDragStart,
    onDragOver,
    onDragLeave,
    onDrop,
    onDragEnd,
  };
}
