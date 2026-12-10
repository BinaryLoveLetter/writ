import axios from "../utils/axios";
import { vectorDiagnosticsPayload } from "./vector-diagnostics-payloads";

export {
  sentenceTransformersDependencyPayload,
  vectorDependencyPayload,
  vectorDiagnosticsPayload,
} from "./vector-diagnostics-payloads";

export function mockVectorDiagnostics(overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      success: true,
      data: vectorDiagnosticsPayload(overrides),
    },
  });
}
