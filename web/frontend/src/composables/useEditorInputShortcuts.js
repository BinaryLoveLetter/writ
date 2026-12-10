import { computed } from "vue";

export function useEditorInputShortcuts({
  content,
  saveContent,
  suggestContinuation,
}) {
  const paragraphs = computed(() => {
    return content.value.split("\n").filter((p) => p.trim()).length;
  });

  function handleEditorKeydown(e) {
    if (e.key !== "Tab") {
      return;
    }

    e.preventDefault();
    const textarea = e.target;
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    const inserted = "    ";

    content.value =
      content.value.substring(0, start) +
      inserted +
      content.value.substring(end);

    setTimeout(() => {
      textarea.selectionStart = textarea.selectionEnd = start + inserted.length;
    }, 0);
  }

  function handleWindowKeydown(e) {
    if (!e.ctrlKey && !e.metaKey) {
      return;
    }

    if (e.key === "s") {
      e.preventDefault();
      saveContent();
    } else if (e.key === "Enter" && e.shiftKey) {
      e.preventDefault();
      suggestContinuation();
    }
  }

  return {
    paragraphs,
    handleEditorKeydown,
    handleWindowKeydown,
  };
}
