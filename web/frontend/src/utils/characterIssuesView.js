export const TYPE_LABELS = {
  dead_character_active: "死亡角色行动",
  name_title_confusion: "称呼混乱",
  similar_name_proximity: "同姓角色混淆",
  relationship_reversal_no_foreshadowing: "关系反转无铺垫",
  ability_sudden_jump: "能力突然跳级",
  ability_multi_jump: "能力连跳",
  ability_sudden_loss: "能力突然跌落",
  personality_mutation: "性格突变",
  dynamic_state_conflict: "动态状态冲突",
};

export function typeLabel(type) {
  return TYPE_LABELS[type] || type;
}

export function issueDraftKey(chapter, issue) {
  return `${chapter.chapter_number}-${chapter.issues.indexOf(issue)}`;
}

export function severityLabel(severity) {
  return severity === "critical" ? "🔴 严重" : "🟡 提醒";
}

export function issueChapters(chapters) {
  return (chapters || [])
    .filter((chapter) => chapter.has_issues)
    .map((chapter) => ({ ...chapter, _expanded: false }));
}

export function characterResponseData(responseData, fallback = {}) {
  return responseData?.data || responseData || fallback;
}

export function characterStatusListFromResponse(responseData) {
  const data = characterResponseData(responseData, []);
  return Array.isArray(data) ? data : [];
}

export function characterIssuesFromResponse(responseData) {
  const data = characterResponseData(responseData, {});
  return {
    summary: {
      total_chapters: data.total_chapters,
      chapters_with_issues: data.chapters_with_issues,
      chapters_with_critical: data.chapters_with_critical,
      total_issues: data.total_issues,
    },
    chapters: issueChapters(data.chapters),
  };
}

export function characterIssueDraftFromResponse(responseData) {
  const data = characterResponseData(responseData, {});
  return {
    draft_content: data.draft_content || "",
    original_word_count: data.original_word_count || 0,
    draft_word_count: data.draft_word_count || 0,
    chapter_number: data.chapter_number || 0,
    issue_type: data.issue_type || "",
    issue_description: data.issue_description || "",
    loading: false,
    error: "",
  };
}

export function characterIssueApplyResultFromResponse(responseData) {
  const data = characterResponseData(responseData, {});
  return {
    success: true,
    revision_id: data.revision_id,
  };
}
