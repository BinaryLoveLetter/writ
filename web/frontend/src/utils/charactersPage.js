export function defaultCharacterForm() {
  return {
    name: "",
    role: "supporting",
    gender: "",
    age: "",
    personality: "",
    appearance: "",
    background: "",
    relationships: "",
  };
}

export function characterFormFromCharacter(character = {}) {
  return {
    name: character.name || "",
    role: character.role || "supporting",
    gender: character.gender || "",
    age: character.age || "",
    personality: character.personality || "",
    appearance: character.appearance || "",
    background: character.background || "",
    relationships: character.relationships || "",
  };
}

export function updateKnownCharacterField(target, field, value) {
  if (!Object.prototype.hasOwnProperty.call(target, field)) return target;
  return {
    ...target,
    [field]: value,
  };
}

export function templateOptionsFromPresets(presets) {
  if (!presets || Object.keys(presets).length === 0) return [];

  return Object.entries(presets).map(([key, preset]) => ({
    key,
    label: preset.label || key,
    role: preset.role || "supporting",
  }));
}

export function characterTemplatesFromResponse(responseData, fallback = []) {
  return responseData?.data || fallback;
}

export function charactersFromResponse(responseData) {
  const data = responseData?.data || responseData || [];
  return Array.isArray(data) ? data : [];
}

export function batchCharactersFromInput(input, novelId) {
  if (!input || !input.trim()) return [];

  return input
    .trim()
    .split("\n")
    .filter((line) => line.trim())
    .map((line) => {
      const parts = line.split(",").map((part) => part.trim());
      return {
        name: parts[0],
        role_type: parts[1] || "supporting",
        novel_id: novelId,
      };
    });
}

export function templateCharacterPayload(templateChar, novelId) {
  return {
    novel_id: novelId,
    template_key: templateChar.template_key,
    name: templateChar.name,
  };
}

export function batchCharactersPayload(characters, novelId) {
  return {
    characters,
    novel_id: novelId,
  };
}

export function relationshipGraphFromResponse(responseData = {}) {
  const data = responseData.data || responseData;
  return {
    nodes: data.nodes || [],
    links: data.links || [],
  };
}
