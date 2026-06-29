import axios from "./axios";
import { downloadText } from "./downloadText";
import { exportPayload, exportStatusMessage } from "./narrativeDiagnosticsView";

export async function downloadNarrativeExport({
  currentNovelId,
  endpoint,
  fallbackFilename,
  format,
  messageRef,
  prefix,
  unavailableSuffix,
}) {
  const { data } = await axios.get(`/novels/${currentNovelId}/${endpoint}`, {
    params: { format },
    silent: true,
  });
  const payload = exportPayload(data, format, fallbackFilename);
  const downloaded = downloadText(
    payload.content,
    payload.filename,
    payload.contentType,
  );
  messageRef.value = exportStatusMessage({
    downloaded,
    format: payload.format,
    prefix,
    unavailableSuffix,
  });
}
