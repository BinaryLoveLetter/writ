export function normalizedReferenceIds(value) {
  const items = Array.isArray(value)
    ? value
    : typeof value === "string"
      ? value.split(",")
      : [];
  return [
    ...new Set(
      items
        .filter((id) => typeof id === "string" || typeof id === "number")
        .map((id) => String(id).trim())
        .filter(Boolean),
    ),
  ].slice(0, 3);
}

export function referenceSettingsForNovel(novel = {}) {
  const referenceIds = normalizedReferenceIds(novel?.reference_ids);
  const mode = novel?.reference_mode;
  return {
    reference_mode: ["auto", "manual", "off"].includes(mode)
      ? mode
      : referenceIds.length > 0
        ? "manual"
        : "auto",
    reference_ids: referenceIds,
  };
}

export function referenceSmartSearchPayload(query = "", limit = 20) {
  return {
    query,
    limit,
  };
}

export function referencesFromSmartSearch(responseData, fallback = []) {
  return responseData?.data || fallback;
}

export function hasUsableStyleNotes(reference = {}) {
  if (!reference.style_notes) return false;
  try {
    const parsed = JSON.parse(reference.style_notes);
    return !!(parsed.language_style || parsed.rhythm || parsed.plot_patterns);
  } catch {
    return false;
  }
}

export function referencesWithStyleNotes(references = []) {
  return references.filter((reference) => hasUsableStyleNotes(reference));
}

export function nextSelectedReferenceIds({
  selectedIds = [],
  refId,
  maxSelected = 3,
}) {
  const index = selectedIds.indexOf(refId);
  if (index >= 0) {
    return {
      selectedIds: selectedIds.filter((id) => id !== refId),
      exceeded: false,
    };
  }
  if (selectedIds.length >= maxSelected) {
    return {
      selectedIds,
      exceeded: true,
    };
  }
  return {
    selectedIds: [...selectedIds, refId],
    exceeded: false,
  };
}
