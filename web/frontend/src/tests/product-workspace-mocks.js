import axios from "../utils/axios";
import {
  workspaceCheckpointsPayload,
  workspaceNovelTwoOperationsSummaryPayload,
  workspaceNovelTwoPublishReadinessPayload,
  workspaceOperationsSummaryPayload,
  workspacePublishReadinessPayload,
  workspaceTaskSnapshotsPayload,
} from "./product-workspace-payloads";

export function mockWorkspaceLoad() {
  axios.get
    .mockResolvedValueOnce({
      data: {
        data: workspaceTaskSnapshotsPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: workspaceCheckpointsPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: workspaceOperationsSummaryPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: workspacePublishReadinessPayload(),
      },
    });
}

export function mockWorkspaceRefreshForNovelTwo() {
  axios.get
    .mockResolvedValueOnce({ data: { data: { items: [] } } })
    .mockResolvedValueOnce({ data: { data: [] } })
    .mockResolvedValueOnce({
      data: {
        data: workspaceNovelTwoOperationsSummaryPayload(),
      },
    })
    .mockResolvedValueOnce({
      data: {
        data: workspaceNovelTwoPublishReadinessPayload(),
      },
    });
}

export {
  workspaceCheckpointsPayload,
  workspaceNovelTwoOperationsSummaryPayload,
  workspaceNovelTwoPublishReadinessPayload,
  workspaceOperationsSummaryPayload,
  workspacePublishReadinessPayload,
  workspaceTaskSnapshotsPayload,
};
