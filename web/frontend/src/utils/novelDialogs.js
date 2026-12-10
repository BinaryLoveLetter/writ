export function defaultCreateForm() {
  return {
    title: "",
    author: "",
    genres: [],
    ending_style: "",
    reference_mode: "auto",
    reference_ids: [],
  };
}

export function normalizedGenres(genre) {
  if (typeof genre === "string") {
    return genre
      .split(",")
      .map((item) => item.trim())
      .filter((item) => item);
  }
  if (Array.isArray(genre)) return [...genre];
  return [];
}

export function toggleListItem(items = [], value) {
  return items.includes(value)
    ? items.filter((item) => item !== value)
    : [...items, value];
}

export function addTrimmedUnique(items = [], rawValue = "") {
  const value = rawValue.trim();
  if (!value || items.includes(value)) return items;
  return [...items, value];
}

export function removeAt(items = [], index) {
  return items.filter((_, itemIndex) => itemIndex !== index);
}

export function variantDescription(variant) {
  return `\n\n【创意方向】${variant.variant_name} | 核心概念：${variant.core_concept} | 核心冲突：${variant.main_conflict} | 主角类型：${variant.protagonist_type} | 故事走向：${variant.story_arc} | 开篇钩子：${variant.hook} | 独特卖点：${variant.unique_element}`;
}

export function variantRequestPayload(createForm) {
  return {
    title: createForm.title,
    genre: createForm.genres.join(","),
    description: "",
  };
}

export function variantsFromResponse(responseData) {
  return (responseData?.data || responseData || {}).variants || [];
}

export function createNovelPayload(
  createForm,
  quickSetupData,
  selectedVariant,
) {
  const novelData = {
    ...createForm,
    ...referenceSettingsForNovel(createForm),
    genre: createForm.genres.join(","),
  };
  delete novelData.genres;

  if (quickSetupData) {
    novelData.writing_style = quickSetupData.recommended_writing_style;
    novelData.plot_structure = quickSetupData.recommended_plot_structure;
    novelData.thrill_density = quickSetupData.recommended_thrill_density;
    novelData.quality_threshold = quickSetupData.recommended_quality_threshold;
    novelData.world_setting = quickSetupData.world_setting;
  }

  if (selectedVariant) {
    novelData.writing_style = novelData.writing_style || selectedVariant.tone;
    novelData.description =
      (novelData.description || "") + variantDescription(selectedVariant);
  }

  return novelData;
}

export function updateNovelPayload(currentNovel) {
  const updateData = {
    ...currentNovel,
    ...referenceSettingsForNovel(currentNovel),
    genre: currentNovel.genres.join(","),
  };
  delete updateData.genres;
  return updateData;
}
import { referenceSettingsForNovel } from "./editorReferences";
