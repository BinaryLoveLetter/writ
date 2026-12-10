export function formatDashboardTotalWords(totalWords) {
  return totalWords > 10000
    ? `${(totalWords / 10000).toFixed(1)}万`
    : totalWords.toLocaleString();
}

export function normalizeNovelStats(novelStats = []) {
  let totalWords = 0;
  const details = [];

  for (const stats of novelStats) {
    totalWords += stats.total_words || 0;
    details.push({
      id: stats.id,
      title: stats.title,
      genre: stats.genre,
      chapter_count: stats.chapter_count || 0,
      total_words: stats.total_words || 0,
    });
  }

  return { totalWords, details };
}

export function dashboardResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function examplePreviewData(responseData, fallback = null) {
  return dashboardResponseData(responseData, fallback);
}

export function applyNovelStatsToNovels(novels = [], novelStats = []) {
  const statsById = new Map(novelStats.map((stats) => [stats.id, stats]));

  for (const novel of novels) {
    const stats = statsById.get(novel.id);
    if (stats) {
      novel.chapter_count = stats.chapter_count || 0;
      novel.total_words = stats.total_words || 0;
    }
  }
}

export function workspaceNovelsWithStats(
  recentNovels = [],
  novelWordDetails = [],
) {
  return recentNovels.map((novel) => {
    const stats = novelWordDetails.find((item) => item.id === novel.id);
    return {
      ...novel,
      chapter_count: stats?.chapter_count ?? novel.chapter_count ?? 0,
      total_words: stats?.total_words ?? novel.total_words ?? 0,
    };
  });
}

export function toggleGenreSelection(genres, genre) {
  return genres.includes(genre)
    ? genres.filter((item) => item !== genre)
    : [...genres, genre];
}

export function quickNovelPayload(quickNovel) {
  return {
    title: quickNovel.title.trim(),
    author: quickNovel.author.trim() || "匿名",
    genre: quickNovel.genres.join(","),
    description: "",
  };
}

export function resetQuickNovel() {
  return { title: "", author: "", genres: [] };
}

export function resolveCreatedNovelId(response) {
  return (
    response?.data?.novel_id ||
    response?.data?.id ||
    response?.novel_id ||
    response?.id ||
    null
  );
}
