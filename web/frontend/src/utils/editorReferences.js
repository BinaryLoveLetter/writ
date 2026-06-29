export function referenceSmartSearchPayload(genre = "") {
  return {
    query: genre,
    limit: 20,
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
