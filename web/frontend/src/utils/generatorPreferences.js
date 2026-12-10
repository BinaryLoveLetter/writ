import { DEFAULT_GENERATOR_CONFIG } from "./generatorConfig";

const GENERATOR_PREFERENCES_KEY = "writ.generator.preferences.v1";

function storageAvailable() {
  return typeof window !== "undefined" && Boolean(window.localStorage);
}

function sanitizeConfig(config) {
  return {
    ...DEFAULT_GENERATOR_CONFIG,
    ...(config && typeof config === "object" ? config : {}),
  };
}

function sanitizeVolumeList(volumeList) {
  if (!Array.isArray(volumeList)) return [];
  return volumeList
    .filter((volume) => volume && typeof volume === "object")
    .map((volume) => ({ ...volume }));
}

export function loadGeneratorPreferences() {
  if (!storageAvailable()) return null;
  try {
    const raw = window.localStorage.getItem(GENERATOR_PREFERENCES_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object") return null;
    return {
      selectedScale:
        typeof parsed.selectedScale === "string"
          ? parsed.selectedScale
          : "short_story",
      config: sanitizeConfig(parsed.config),
      volumeList: sanitizeVolumeList(parsed.volumeList),
    };
  } catch {
    return null;
  }
}

export function saveGeneratorPreferences({
  selectedScale,
  config,
  volumeList,
}) {
  if (!storageAvailable()) return false;
  try {
    window.localStorage.setItem(
      GENERATOR_PREFERENCES_KEY,
      JSON.stringify({
        selectedScale: selectedScale || "short_story",
        config: sanitizeConfig(config),
        volumeList: sanitizeVolumeList(volumeList),
      }),
    );
    return true;
  } catch {
    return false;
  }
}
