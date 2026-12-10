import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import ChapterInterventionPanel from "../components/ChapterInterventionPanel.vue";
import {
  mockEmptyInterventionsWithMissingSelfCheckPlan,
  mockExecution,
  mockInterventions,
  mockLowScoreInterventions,
  mockLowScoreInterventionsWithLatestBatch,
  mockLowScoreSelfCheckPlan,
} from "./chapter-intervention-panel-mocks";
import { mockQueue } from "./chapter-intervention-queue-mocks";
import {
  mockRevisionBatchCancel,
  mockRevisionBatchResume,
  mockRevisionBatchRetryStart,
  mockRevisionBatchStart,
  mockRevisionBatchStatus,
  mockRevisionBatchStatusWithFailure,
} from "./chapter-intervention-revision-batch-mocks";
import {
  mockRevisionApply,
  mockRevisionDraft,
  mockRevisionRollback,
} from "./chapter-intervention-revision-draft-mocks";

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

export function resetChapterInterventionMocks() {
  vi.clearAllMocks();
  vi.useRealTimers();
}

export function useChapterInterventionFakeTimers() {
  vi.useFakeTimers();
}

export function advanceChapterInterventionTimers(ms = 1200) {
  return vi.advanceTimersByTimeAsync(ms);
}

export function queueInterventions() {
  mockInterventions();
}

export function queueLowScoreInterventions() {
  mockLowScoreInterventions();
}

export function queueLowScoreInterventionsWithLatestBatch() {
  mockLowScoreInterventionsWithLatestBatch();
}

export function queueEmptyInterventionsWithMissingSelfCheckPlan() {
  mockEmptyInterventionsWithMissingSelfCheckPlan();
}

export function queueLowScoreSelfCheckPlan(options = {}) {
  mockLowScoreSelfCheckPlan(options);
}

export function queueSelfCheckQueue(
  actionType = "run_missing_self_checks",
  chapterNumber = 1,
  status = "missing",
  options = {},
) {
  mockQueue(actionType, chapterNumber, status, options);
}

export function queueSelfCheckExecution(chapterNumber = 1) {
  mockExecution(chapterNumber);
}

export function queueRevisionDraft(chapterNumber = 2) {
  mockRevisionDraft(chapterNumber);
}

export function queueRevisionApply(chapterNumber = 2) {
  mockRevisionApply(chapterNumber);
}

export function queueRevisionRollback(chapterNumber = 2) {
  mockRevisionRollback(chapterNumber);
}

export function queueRevisionBatchStart() {
  mockRevisionBatchStart();
}

export function queueRevisionBatchStatus() {
  mockRevisionBatchStatus();
}

export function queueRevisionBatchCancel() {
  mockRevisionBatchCancel();
}

export function queueRevisionBatchStatusWithFailure() {
  mockRevisionBatchStatusWithFailure();
}

export function queueRevisionBatchRetryStart() {
  mockRevisionBatchRetryStart();
}

export function queueRevisionBatchResume() {
  mockRevisionBatchResume();
}

export function flushChapterInterventionPromises() {
  return flushPromises();
}

export async function mountChapterInterventionPanel(
  props = { novelId: "novel-1" },
) {
  const wrapper = mount(ChapterInterventionPanel, { props });
  await flushChapterInterventionPromises();
  return wrapper;
}

export async function mountChapterInterventionAfterLoad(
  props = { novelId: "novel-1" },
) {
  queueInterventions();
  return mountChapterInterventionPanel(props);
}
