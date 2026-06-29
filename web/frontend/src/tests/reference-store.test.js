import { describe, expect, it } from "vitest";
import {
  getStoreAxios,
  queueStoreGetResponse,
  setupPiniaStoreTest,
} from "./store-test-utils";
import { useReferenceStore } from "../stores/reference";

describe("Reference Store", () => {
  setupPiniaStoreTest();

  it("fetches paged references and pagination state", async () => {
    queueStoreGetResponse({
      items: [{ id: "ref-1", title: "资料一" }],
      pagination: { page: 1, total: 2, total_pages: 2 },
    });

    const store = useReferenceStore();
    await store.fetchReferences();

    const axios = getStoreAxios();
    expect(axios.get).toHaveBeenCalledWith("/references/", {
      params: { page: 1, page_size: 50 },
    });
    expect(store.references).toEqual([{ id: "ref-1", title: "资料一" }]);
    expect(store.currentPage).toBe(1);
    expect(store.totalCount).toBe(2);
    expect(store.totalPages).toBe(2);
    expect(store.hasMore).toBe(true);
    expect(store.loading).toBe(false);
  });

  it("appends references through loadMore", async () => {
    queueStoreGetResponse({
      items: [{ id: "ref-1" }],
      pagination: { page: 1, total: 2, total_pages: 2 },
    });
    queueStoreGetResponse({
      items: [{ id: "ref-2" }],
      pagination: { page: 2, total: 2, total_pages: 2 },
    });

    const store = useReferenceStore();
    await store.fetchReferences();
    await store.loadMore();

    expect(store.references).toEqual([{ id: "ref-1" }, { id: "ref-2" }]);
    expect(store.currentPage).toBe(2);
    expect(store.hasMore).toBe(false);
  });

  it("fetches references from flat responses", async () => {
    const refs = [{ id: "flat-ref", title: "扁平资料" }];
    const axios = getStoreAxios();
    axios.get.mockResolvedValueOnce({ data: refs });

    const store = useReferenceStore();
    await store.fetchReferences(3);

    expect(store.references).toEqual(refs);
    expect(store.currentPage).toBe(3);
    expect(store.totalCount).toBe(0);
    expect(store.totalPages).toBe(0);
    expect(store.hasMore).toBe(false);
  });
});
