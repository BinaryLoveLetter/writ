import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import NarrativeDiagnosticsPanel from "../components/NarrativeDiagnosticsPanel.vue";
import {
  mockDrillResult,
  mockGoNoGoExport,
  mockGoNoGoSnapshotSave,
  mockNarrativeDiagnostics,
  mockNarrativeNoGoDiagnostics,
  mockShadowPromptAuditExport,
  mockShadowPromptAuditRun,
  mockUrlObjectMethods,
  shadowPromptAuditPayload,
} from "./narrative-diagnostics-panel-mocks";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

export const axios = mockAxios;

export function resetNarrativeDiagnosticsMocks() {
  vi.clearAllMocks();
  mockUrlObjectMethods();
}

export function queueNarrativeDiagnostics(options = {}) {
  mockNarrativeDiagnostics(options);
}

export function queueDrillResult() {
  mockDrillResult();
}

export function queueGoNoGoSnapshotSave() {
  mockGoNoGoSnapshotSave();
}

export function queueGoNoGoExport() {
  mockGoNoGoExport();
}

export function queueShadowPromptAuditRun() {
  mockShadowPromptAuditRun();
}

export function queueShadowPromptAuditExport() {
  mockShadowPromptAuditExport();
}

export function queueNarrativeNoGoDiagnostics() {
  mockNarrativeNoGoDiagnostics();
}

export function latestShadowPromptAuditPayload(overrides = {}) {
  return shadowPromptAuditPayload(overrides);
}

export function flushNarrativeDiagnosticsPromises() {
  return flushPromises();
}

export async function mountNarrativeDiagnosticsPanel(
  props = { novelId: "novel-1" },
) {
  const wrapper = mount(NarrativeDiagnosticsPanel, { props });
  await flushNarrativeDiagnosticsPromises();
  return wrapper;
}

export async function mountNarrativeDiagnosticsAfterLoad(
  props = { novelId: "novel-1" },
  options = {},
) {
  queueNarrativeDiagnostics(options);
  return mountNarrativeDiagnosticsPanel(props);
}
