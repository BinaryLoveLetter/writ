import axios from "../utils/axios";
import {
  calibrationReportPayload,
  manualReviewPlanPayload,
  publishReadinessPayload,
} from "./publish-readiness-payloads";

export {
  calibrationReportPayload,
  manualReviewPlanPayload,
  publishReadinessPayload,
} from "./publish-readiness-payloads";

export function mockPublishReadiness() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: publishReadinessPayload(),
    },
  });
  axios.get.mockResolvedValueOnce({
    data: {
      data: manualReviewPlanPayload(),
    },
  });
}

export function mockPublishReadinessThresholds() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        llm_calls: false,
        thresholds: [
          {
            name: "min_progress_pct",
            value: 100,
            unit: "percent",
            severity: "blocker",
            issue_code: "progress.incomplete",
            meaning: "Minimum completion required.",
          },
        ],
        fixed_checks: [
          {
            issue_code: "chapters.none",
            severity: "blocker",
            meaning: "At least one chapter must exist.",
          },
        ],
      },
    },
  });
}

export function mockEmptyCalibrationReport() {
  axios.get.mockResolvedValueOnce({
    data: {
      data: {
        total_records: 0,
        verdict_counts: { pass: 0, needs_edit: 0, reject: 0 },
        records: [],
      },
    },
  });
}

export function mockCalibrationReport(report = calibrationReportPayload()) {
  axios.get.mockResolvedValueOnce({
    data: { data: report },
  });
}

export function mockCalibrationSave() {
  axios.post.mockResolvedValueOnce({
    data: {
      data: {
        id: "calibration-1",
        manual_verdict: "needs_edit",
      },
    },
  });
}

export function createCalibrationReport() {
  return calibrationReportPayload();
}
