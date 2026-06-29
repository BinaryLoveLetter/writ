import axios from "./axios";
import {
  normalizeDiagnosticsResponses,
  optionalShadowPromptAuditResponse,
  optionalShadowPromptTrendResponse,
} from "./narrativeDiagnosticsView";

export async function fetchNarrativeDiagnostics(currentNovelId) {
  const responses = await Promise.all([
    axios.get(`/novels/${currentNovelId}/narrative-diagnostics`, {
      params: { recent_limit: 3 },
      silent: true,
    }),
    axios.get(`/novels/${currentNovelId}/narrative-context-pack-readiness`, {
      silent: true,
    }),
    axios.get(`/novels/${currentNovelId}/narrative-context-shadow/trend`, {
      params: { limit: 20 },
      silent: true,
    }),
    axios.get(`/novels/${currentNovelId}/narrative-prompt-assembly-preview`, {
      silent: true,
    }),
    axios.get(`/novels/${currentNovelId}/narrative-go-no-go`, {
      silent: true,
    }),
    axios.get(`/novels/${currentNovelId}/narrative-go-no-go/snapshots`, {
      params: { limit: 5 },
      silent: true,
    }),
    axios
      .get(`/novels/${currentNovelId}/narrative-shadow-prompt-audit`, {
        silent: true,
      })
      .catch(optionalShadowPromptAuditResponse),
    axios
      .get(`/novels/${currentNovelId}/narrative-shadow-prompt-audit/trend`, {
        params: { limit: 20 },
        silent: true,
      })
      .catch(optionalShadowPromptTrendResponse),
  ]);
  return normalizeDiagnosticsResponses(responses);
}
