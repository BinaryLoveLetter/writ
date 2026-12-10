import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreDeleteResponse,
  queueStoreGetResponse,
  queueStorePostResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useReferenceStore } from "../stores/reference";

describe("Reference Store mutations", () => {
  setupPiniaStoreTest();

  it("adds references and refreshes list", async () => {
    const store = useReferenceStore();
    const axios = getStoreAxios();

    queueStorePostResponse({ success: true, data: { id: "ref-1" } });
    queueStoreGetResponse({
      items: [{ id: "ref-1" }],
      pagination: { total: 1 },
    });

    await expect(
      store.addReference({ title: "资料一", content: "摘要" }),
    ).resolves.toEqual({ success: true, data: { id: "ref-1" } });
    expect(axios.post).toHaveBeenCalledWith("/references/add-reference", {
      title: "资料一",
      content: "摘要",
    });
  });

  it("deletes references and updates list state", async () => {
    const store = useReferenceStore();
    const axios = getStoreAxios();

    store.references = [{ id: "ref-1" }, { id: "ref-2" }];
    store.totalCount = 2;
    queueStoreDeleteResponse();
    await store.deleteReference("ref-1");

    expect(axios.delete).toHaveBeenCalledWith("/references/ref-1");
    expect(store.references).toEqual([{ id: "ref-2" }]);
    expect(store.totalCount).toBe(1);
  });
});
