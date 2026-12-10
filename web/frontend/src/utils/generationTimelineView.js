export function phaseOverviewData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function phaseOverviewStateFromResponse(responseData) {
  const data = phaseOverviewData(responseData, {});
  return {
    phases: data.phases || [],
    errorSummary: data.error_summary || "",
    retryCount: data.retry_count || 0,
    storyScaleQualityEvents: data.story_scale_quality_events || [],
    storyScaleHealthCheck: data.story_scale_health_check || null,
    phaseReviewGate: data.phase_review_gate || null,
  };
}
