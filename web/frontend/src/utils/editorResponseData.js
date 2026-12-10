export function costReportFromResponse(responseData, fallback = null) {
  return responseData?.data || fallback;
}

export function publishResultFromResponse(responseData, fallback = {}) {
  return responseData?.data || fallback;
}
