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
        data: {
          novel_id: "novel-1",
          primary_action: { event: "open-generator", label: "继续创作" },
          workflow_steps: [
            { key: "novel_setup", status: "complete", label: "完善基础设定" },
          ],
        },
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
        data: {
          novel_id: "novel-2",
          primary_action: { event: "open-generator", label: "继续创作" },
          workflow_steps: [
            { key: "novel_setup", status: "complete", label: "完善基础设定" },
          ],
        },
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
