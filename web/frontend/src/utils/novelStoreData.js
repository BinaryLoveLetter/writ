export function novelStoreResponseData(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}

export function novelsFromResponse(responseData) {
  const data = novelStoreResponseData(responseData, []);
  return Array.isArray(data) ? data : [];
}

export function novelFromResponse(responseData) {
  return novelStoreResponseData(responseData, null);
}
