export function chapterStoreResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function chaptersFromResponse(responseData) {
  const data = chapterStoreResponseData(responseData, []);
  return Array.isArray(data) ? data : [];
}

export function chapterFromResponse(responseData) {
  return chapterStoreResponseData(responseData, null);
}
