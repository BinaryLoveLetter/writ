export function contextPreviewResponseData(responseData, fallback = null) {
  if (Object.prototype.hasOwnProperty.call(responseData || {}, "data")) {
    return responseData.data ?? fallback;
  }
  return responseData ?? fallback;
}

export function filterContextEntries(data) {
  if (!data || typeof data !== "object" || Array.isArray(data)) return null;

  const filtered = {};
  for (const [key, value] of Object.entries(data)) {
    if (
      value &&
      typeof value === "string" &&
      value.trim() &&
      key !== "success"
    ) {
      filtered[key] = value;
    }
  }
  return Object.keys(filtered).length > 0 ? filtered : null;
}

export function contextPreviewFromResponse(responseData) {
  return filterContextEntries(contextPreviewResponseData(responseData));
}
