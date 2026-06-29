import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import PublishReadinessPanel from "../components/PublishReadinessPanel.vue";
import {
  mockCalibrationReport,
  mockCalibrationSave,
  mockEmptyCalibrationReport,
  mockPublishReadiness,
  mockPublishReadinessThresholds,
} from "./publish-readiness-panel-mocks";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetPublishReadinessMocks() {
  vi.clearAllMocks();
}

export function queuePublishReadiness() {
  mockPublishReadiness();
}

export function queuePublishReadinessThresholds() {
  mockPublishReadinessThresholds();
}

export function queueEmptyCalibrationReport() {
  mockEmptyCalibrationReport();
}

export function queueCalibrationReport(report) {
  mockCalibrationReport(report);
}

export function queueCalibrationSave() {
  mockCalibrationSave();
}

export function flushPublishReadinessPromises() {
  return flushPromises();
}

export async function mountPublishReadinessPanel(
  props = { novelId: "novel-1" },
) {
  const wrapper = mount(PublishReadinessPanel, { props });
  await flushPublishReadinessPromises();
  return wrapper;
}

export async function mountPublishReadinessAfterLoad(
  props = { novelId: "novel-1" },
) {
  queuePublishReadiness();
  return mountPublishReadinessPanel(props);
}
