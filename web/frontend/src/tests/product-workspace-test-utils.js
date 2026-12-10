import { mount, flushPromises } from "@vue/test-utils";
import { vi } from "vitest";
import ProductWorkspace from "../components/ProductWorkspace.vue";
import {
  mockWorkspaceLoad,
  mockWorkspaceRefreshForNovelTwo,
} from "./product-workspace-mocks";

const mockAxios = vi.hoisted(() => ({
  get: vi.fn(),
}));

vi.mock("../utils/axios", () => ({
  default: mockAxios,
}));

vi.mock("../utils/toast", () => ({
  showToast: vi.fn(),
}));

export const axios = mockAxios;

export function resetProductWorkspaceMocks() {
  vi.clearAllMocks();
}

export function queueWorkspaceLoad() {
  mockWorkspaceLoad();
}

export function queueWorkspaceRefreshForNovelTwo() {
  mockWorkspaceRefreshForNovelTwo();
}

export function flushProductWorkspacePromises() {
  return flushPromises();
}

export async function mountProductWorkspace(
  props = { novels: [{ id: "novel-1", title: "测试小说", genre: "玄幻" }] },
) {
  const wrapper = mount(ProductWorkspace, { props });
  await flushProductWorkspacePromises();
  return wrapper;
}

export async function mountProductWorkspaceAfterLoad(props) {
  queueWorkspaceLoad();
  return mountProductWorkspace(props);
}
