export * from "./generatorActions";
export * from "./generatorConfig";
export * from "./generatorProgress";

export function updateVolumeFieldAt(volumeList, index, field, value) {
  if (volumeList[index]) {
    volumeList[index][field] = value;
  }
}

export function updateVolumeTitleAt(volumeList, index, title) {
  updateVolumeFieldAt(volumeList, index, "title", title);
}

export function formatGeneratorCheckpointTime(savedAt) {
  const date = new Date(savedAt);
  if (Number.isNaN(date.getTime())) return savedAt;
  return date.toLocaleString();
}
