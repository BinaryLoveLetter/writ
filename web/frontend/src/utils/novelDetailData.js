export function novelDetailResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function novelHealthLevel(healthData) {
  if (!healthData) return "";
  const score = healthData.overall_health;
  if (score >= 80) return "good";
  if (score >= 60) return "warning";
  return "danger";
}

export function genreArrayFromNovel(novel = {}) {
  if (!novel.genre || typeof novel.genre !== "string") return [];
  return novel.genre
    .split(",")
    .map((genre) => genre.trim())
    .filter((genre) => genre);
}
