import { effectScope, reactive, ref, watch } from "vue";
import { createPinia, setActivePinia } from "pinia";
import { vi } from "vitest";
import axios from "../utils/axios";
import { useChapterStore } from "../stores/chapter";
import { useEditorChapterSession } from "../composables/useEditorChapterSession";
import { useEditorAiActions } from "../composables/useEditorAiActions";
import { useEditorQualityTools } from "../composables/useEditorQualityTools";

export const VERSION_1 = "a".repeat(64);
export const VERSION_2 = "b".repeat(64);
export const VERSION_3 = "c".repeat(64);

export function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}

export function savedResponse(version = VERSION_2) {
  return {
    data: {
      success: true,
      data: {
        saved: true,
        content_version: version,
        revision_id: "revision-1",
        snapshot_created: true,
      },
    },
  };
}

export function conflictError() {
  return {
    response: {
      status: 409,
      data: {
        detail: {
          code: "chapter_version_conflict",
          message: "章节已被其他页面修改，请核对后再保存",
          current_content_version: VERSION_3,
        },
      },
    },
  };
}

export async function createDraftEditor({ version = VERSION_1 } = {}) {
  setActivePinia(createPinia());
  const chapters = {
    "chapter-1": {
      id: "chapter-1",
      novel_id: "novel-1",
      chapter_number: 1,
      title: "第一章",
      content: "作者的原稿",
      content_version: version,
    },
    "chapter-2": {
      id: "chapter-2",
      novel_id: "novel-1",
      chapter_number: 2,
      title: "第二章",
      content: "第二章原稿",
      content_version: VERSION_3,
    },
  };
  axios.get.mockImplementation(async (url) => {
    if (url.startsWith("/chapters/detail/")) {
      return { data: { data: { ...chapters[url.split("/").at(-1)] } } };
    }
    if (url === "/chapters/") {
      return {
        data: { data: Object.values(chapters).map((ch) => ({ ...ch })) },
      };
    }
    return { data: { data: [] } };
  });
  axios.post.mockImplementation(async (url) => {
    if (url === "/detection/rewrite") {
      return {
        data: {
          data: { rewritten_content: "改写候选稿", was_rewritten: true },
        },
      };
    }
    return {
      data: {
        data: {
          content: "AI候选稿",
          saved: false,
          save_status: "preview",
          was_rewritten: true,
        },
      },
    };
  });
  axios.put.mockResolvedValue(savedResponse());

  const scope = effectScope();
  const state = {
    content: ref(""),
    chapterTitle: ref(""),
    outlineText: ref("故事大纲"),
    aiResult: ref(""),
    aiResultMeta: ref(null),
    aiLoading: ref(false),
    aiTab: ref("actions"),
    qualityReport: ref(null),
    directorInput: ref(""),
    directorType: ref(""),
    directorResult: ref(null),
    selectedRefIds: ref(["uuid-ref-a"]),
    referenceMode: ref("manual"),
  };
  const route = reactive({
    query: { novel_id: "novel-1", chapter_id: "chapter-1" },
  });
  const chapterStore = useChapterStore();
  const novelStore = reactive({
    currentNovel: { id: "novel-1", genre: "悬疑" },
  });
  const confirm = vi.fn().mockResolvedValue(true);
  const session = scope.run(() =>
    useEditorChapterSession({
      route,
      router: { replace: vi.fn() },
      chapterStore,
      novelStore,
      confirm,
      ...state,
      resetAIPanelState: () => {
        state.aiResult.value = "";
        state.aiResultMeta.value = null;
      },
      loadAvailableRefs: vi.fn(),
    }),
  );
  await session.loadEditorData();
  scope.run(() => {
    watch([state.content, state.chapterTitle], session.scheduleAutoSave);
  });
  const inputs = {
    ...state,
    ...session,
    chapterStore,
    novelStore,
    confirm,
    saveReferenceSettings: vi.fn().mockResolvedValue(true),
    presetStore: { fetchWorldSettings: vi.fn().mockResolvedValue({}) },
  };
  const actions = scope.run(() => useEditorAiActions(inputs));
  const quality = scope.run(() => useEditorQualityTools(inputs));
  return {
    state,
    session,
    actions,
    quality,
    confirm,
    chapterStore,
    chapters,
    route,
    stop() {
      session.clearAutoSaveTimer();
      scope.stop();
    },
  };
}
