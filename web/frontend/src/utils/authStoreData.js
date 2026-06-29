export function authStatusFromResponse(responseData, fallback) {
  return responseData?.data || responseData || fallback;
}
