import { computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useNovelStore } from "../stores/novel";
import { usePresetStore } from "../stores/preset";
import { useNovelDialogs } from "./useNovelDialogs";
import { GENRE_LIST } from "../utils/constants";

export function useNovelsPage(router = useRouter()) {
  const novelStore = useNovelStore();
  const presetStore = usePresetStore();

  const novels = computed(() => novelStore.novels);
  const loading = computed(() => novelStore.loading);

  const presetGenres = computed(() => {
    const genres = presetStore.genres;
    if (genres && Object.keys(genres).length > 0) {
      return Object.entries(genres).map(([key, val]) => ({
        value: key,
        label: val.label || key,
      }));
    }
    return GENRE_LIST;
  });

  const dialogState = useNovelDialogs({ novelStore, presetStore });

  onMounted(() => {
    novelStore.fetchNovels();
  });

  function viewNovel(novel) {
    router.push(`/novels/${novel.id}`);
  }

  return {
    loading,
    novels,
    presetGenres,
    viewNovel,
    ...dialogState,
  };
}
