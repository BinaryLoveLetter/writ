import axios from "../utils/axios";
import {
  createCancelledRevisionBatchPayload,
  createCompletedRevisionBatchPayload,
  createFailedRevisionBatchPayload,
  createPartiallyCompletedRevisionBatchPayload,
  createPendingRevisionBatchPayload,
} from "./chapter-intervention-revision-batch-payloads";

export * from "./chapter-intervention-revision-batch-payloads";

export function mockRevisionBatchStart() {
  axios.post.mockResolvedValueOnce({
    data: { data: createPendingRevisionBatchPayload() },
  });
}

export function mockRevisionBatchStatus() {
  axios.get.mockResolvedValueOnce({
    data: { data: createCompletedRevisionBatchPayload() },
  });
}

export function mockRevisionBatchCancel() {
  axios.post.mockResolvedValueOnce({
    data: { data: createCancelledRevisionBatchPayload() },
  });
}

export function mockRevisionBatchStatusWithFailure() {
  axios.get.mockResolvedValueOnce({
    data: { data: createFailedRevisionBatchPayload() },
  });
}

export function mockRevisionBatchResume() {
  axios.post.mockResolvedValueOnce({
    data: {
      data: createPartiallyCompletedRevisionBatchPayload({
        recoverable: false,
        pendingError: "",
      }),
    },
  });
}

export function mockRevisionBatchRetryStart() {
  axios.post.mockResolvedValueOnce({
    data: { data: createPartiallyCompletedRevisionBatchPayload() },
  });
}
