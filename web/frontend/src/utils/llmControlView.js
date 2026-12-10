export function formatLlmControlNumber(value) {
  return Number(value || 0).toLocaleString();
}

export function formatLlmControlWords(value) {
  const words = Number(value || 0);
  if (words >= 10000) return `${(words / 10000).toFixed(1)} 万字`;
  return `${words.toLocaleString()} 字`;
}

export function llmControlReportFromResponse(responseData, fallback = null) {
  return responseData?.data || responseData || fallback;
}
