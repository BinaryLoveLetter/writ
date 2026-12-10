export function referenceListFromResponseData(responseData, fallback = []) {
  return responseData?.data || responseData || fallback;
}

export function referenceResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function referencePageStateFromResponse(responseData, page = 1) {
  const rawData = referenceListFromResponseData(responseData, {});
  const items = Array.isArray(rawData) ? rawData : rawData.items || [];
  const pagination = rawData.pagination || responseData?.pagination || {};
  const currentPage = pagination.page || page;
  const totalPages = pagination.total_pages || 0;

  return {
    items,
    currentPage,
    totalCount: pagination.total || 0,
    totalPages,
    hasMore: currentPage < totalPages,
  };
}

export function referenceStatsFromResponse(responseData) {
  return referenceResponseData(responseData, null);
}

export function storageStatsFromResponse(responseData) {
  return referenceResponseData(responseData, null);
}

export function watchFolderPathFromResponse(responseData) {
  return referenceResponseData(responseData, {})?.path || "";
}

export function genreOptionsFromResponse(responseData) {
  return genreOptionsFromTaxonomy(referenceResponseData(responseData, {}));
}

export function semanticSearchStateFromResponse(responseData) {
  const references = referenceListFromResponseData(responseData);
  return {
    references,
    degradedToKeyword: !!responseData?.meta?.degraded_to_keyword,
    resultCount: references.length,
  };
}

export function vectorIndexStatsFromResponse(responseData) {
  return referenceResponseData(responseData, null);
}

export function smartSearchPayload(query, limit = 20) {
  return {
    query,
    limit,
  };
}

export function semanticSearchPayload(query, topK = 20) {
  return {
    query: query.trim(),
    top_k: topK,
  };
}

export function genreOptionsFromTaxonomy(taxonomy = {}) {
  const genres = [];
  for (const [key, value] of Object.entries(taxonomy)) {
    if (value.sub_types) genres.push(...value.sub_types);
    genres.push(key);
  }
  return [...new Set(genres)];
}

export function genreFilterPath(genre) {
  return `/references/by-type/${encodeURIComponent(genre)}`;
}
