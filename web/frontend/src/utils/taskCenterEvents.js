export const EVENT_PAGE_SIZE = 6;

export function normalizeTaskEventsPayload(payload) {
  const rawEvents = Array.isArray(payload) ? payload : payload?.events || [];
  return rawEvents
    .map(normalizeTaskEvent)
    .sort((a, b) => eventSortTime(b) - eventSortTime(a));
}

export function normalizeTaskEventPagination(payload, eventCount = 0) {
  const pagination = payload?.pagination || {};
  return {
    limit: Number(pagination.limit || EVENT_PAGE_SIZE),
    offset: Number(pagination.offset || 0),
    returned_count: Number(pagination.returned_count ?? eventCount),
    total_count: Number(pagination.total_count ?? eventCount),
    has_more: Boolean(pagination.has_more),
    next_offset: pagination.next_offset ?? null,
  };
}

export function defaultTaskEventPagination() {
  return {
    limit: EVENT_PAGE_SIZE,
    offset: 0,
    returned_count: 0,
    total_count: 0,
    has_more: false,
    next_offset: null,
  };
}

export function buildTaskEventsState(
  payload,
  currentEvents = [],
  { append = false } = {},
) {
  const nextEvents = normalizeTaskEventsPayload(payload);
  const events = append ? [...currentEvents, ...nextEvents] : nextEvents;
  return {
    events,
    pagination: normalizeTaskEventPagination(payload, events.length),
  };
}

export function taskEventsPayloadFromResponse(responseData, fallback = {}) {
  if (Object.prototype.hasOwnProperty.call(responseData || {}, "data")) {
    return responseData.data || fallback;
  }
  return responseData || fallback;
}

export function nextTaskEventsOffset(pagination = {}, eventCount = 0) {
  return Number(pagination.next_offset ?? eventCount);
}

export function buildTaskEventsRequestPath({
  novelId = "",
  limit = EVENT_PAGE_SIZE,
  offset = 0,
  timeRange = "all",
  taskType = "",
  severity = "",
  eventType = "",
} = {}) {
  const params = new URLSearchParams();
  if (novelId) params.set("novel_id", novelId);
  params.set("limit", String(limit));
  params.set("offset", String(offset));
  if (taskType) params.set("task_type", taskType);
  if (severity) params.set("severity", severity);
  if (eventType) params.set("event_type", eventType);
  params.set("time_range", timeRange || "all");
  const query = params.toString();
  return query ? `/generator/task-events?${query}` : "/generator/task-events";
}

export function buildTimelineSummary(events = [], pagination = {}) {
  const summary = {
    event_count: events.length,
    total_event_count: Number(pagination.total_count || events.length),
    warning_count: 0,
    error_count: 0,
  };

  for (const event of events) {
    if (event.severity === "warning") summary.warning_count += 1;
    if (event.severity === "error") summary.error_count += 1;
  }

  return summary;
}

export function filterTaskEvents(events = [], filters = {}) {
  const {
    novelId = "",
    taskType = "",
    severity = "",
    eventType = "",
  } = filters;
  return events.filter((event) => {
    if (novelId && event.novel_id && event.novel_id !== novelId) return false;
    if (taskType && event.task_type !== taskType) return false;
    if (severity && event.severity !== severity) return false;
    if (eventType && event.event_type !== eventType) return false;
    return true;
  });
}

export function hasTaskEventFilters(filters = {}) {
  return Boolean(
    filters.taskType ||
    filters.severity ||
    filters.eventType ||
    filters.timeRange !== "all",
  );
}

export function normalizeTaskEvent(event = {}) {
  return {
    ...event,
    id:
      event.id ||
      `${event.task_type || "task"}:${event.task_id || ""}:${event.event_type || ""}:${event.created_at || ""}`,
    task_type: event.task_type || "generation",
    severity: event.severity || "info",
    message: event.message || "",
  };
}

export function eventSortTime(event) {
  const date = new Date(event.created_at || "");
  return Number.isNaN(date.getTime()) ? 0 : date.getTime();
}
