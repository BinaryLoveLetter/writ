import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import VectorDiagnosticsPanel from "../components/VectorDiagnosticsPanel.vue";
import { mockVectorDiagnostics } from "./vector-diagnostics-panel-mocks";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

export const axios = mockAxios;

export function resetVectorDiagnosticsMocks() {
  vi.clearAllMocks();
}

export function queueVectorDiagnostics(overrides = {}) {
  mockVectorDiagnostics(overrides);
}

export function flushVectorDiagnosticsPromises() {
  return flushPromises();
}

export async function mountVectorDiagnosticsPanel() {
  const wrapper = mount(VectorDiagnosticsPanel);
  await flushVectorDiagnosticsPromises();
  return wrapper;
}

export async function mountVectorDiagnosticsAfterLoad(overrides = {}) {
  queueVectorDiagnostics(overrides);
  return mountVectorDiagnosticsPanel();
}
