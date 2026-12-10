import { ref } from "vue";
import axios from "../utils/axios";
import { showToast } from "../utils/toast";
import { useEditorContextGuard } from "./useEditorContextGuard";

const API_BASE = axios.defaults?.baseURL || "/api";

export function useEditorStreaming({
  novelId,
  currentChapterId,
  currentChapter,
  chapterTitle,
  content,
  outlineText,
  aiResult,
  aiResultMeta = ref(null),
  aiLoading,
  aiLoadingText,
  streamProgress,
  editorContext: sharedEditorContext,
}) {
  let streamAbortController = null;
  const editorContext =
    sharedEditorContext ||
    useEditorContextGuard({
      novelId,
      currentChapterId,
      currentChapter,
      chapterTitle,
      content,
    });

  function abortStream() {
    if (streamAbortController) {
      streamAbortController.abort();
      streamAbortController = null;
    }
  }

  async function aiContinueStream() {
    if (aiLoading.value) return;
    if (!novelId.value) {
      showToast("未指定小说", "warning");
      return;
    }
    if (!content.value) {
      showToast("请先输入一些内容作为续写起点", "warning");
      return;
    }

    const requestContext = editorContext.capture();
    aiLoading.value = true;
    aiLoadingText.value = "AI正在续写...";
    aiResult.value = "";
    aiResultMeta.value = null;
    streamProgress.value = 0;
    abortStream();
    streamAbortController = new AbortController();

    try {
      const authToken = localStorage.getItem("auth_token") || "";
      const headers = { "Content-Type": "application/json" };
      if (authToken) {
        headers["Authorization"] = `Bearer ${authToken}`;
      }
      const response = await fetch(`${API_BASE}/chapters/ai-continue`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          novel_id: requestContext.novelId,
          current_content: requestContext.content,
          continue_length: 3000,
          style_hint: "",
          outline: outlineText.value,
          stream: true,
        }),
        signal: streamAbortController.signal,
      });
      if (!editorContext.isCurrent(requestContext)) {
        abortStream();
        return;
      }

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (!editorContext.isCurrent(requestContext)) {
          abortStream();
          return;
        }
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          let data;
          try {
            data = JSON.parse(line.slice(6));
          } catch {
            continue;
          }

          if (data.error) {
            throw new Error(data.error);
          }
          if (data.done) {
            aiLoadingText.value = `续写完成！共 ${data.length} 字`;
            break;
          }
          if (data.content) {
            editorContext.publishCandidate(
              aiResult,
              aiResultMeta,
              aiResult.value + data.content,
              requestContext,
              "流式续写",
            );
            streamProgress.value = data.length;
          }
        }
      }

      showToast(`流式续写完成，共 ${streamProgress.value} 字`, "success");
    } catch (error) {
      if (!editorContext.isCurrent(requestContext)) return;
      console.error("流式续写失败:", error);
      showToast("流式续写失败: " + error.message, "error");
    } finally {
      aiLoading.value = false;
      streamProgress.value = 0;
    }
  }

  return {
    aiContinueStream,
    abortStream,
  };
}
