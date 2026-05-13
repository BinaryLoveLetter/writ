import { mount, flushPromises } from "@vue/test-utils";
import { describe, it, expect, beforeEach, vi } from "vitest";
import VectorDiagnosticsPanel from "../components/VectorDiagnosticsPanel.vue";

vi.mock("../utils/axios", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

import axios from "../utils/axios";

function mockDiagnostics(overrides = {}) {
  axios.get.mockResolvedValueOnce({
    data: {
      success: true,
      data: {
        readiness: "ready",
        degraded_to_keyword: false,
        degrade_reason: null,
        total_vectors: 1500,
        index_type: "Flat",
        index_dir: "data/vector_index",
        embedding_model: "BAAI/bge-m3",
        model_backend: "sentence_transformers",
        device: "cpu",
        gpu_name: null,
        runtime: {
          model_checked: true,
          semantic_search_ready: true,
        },
        dependencies: [
          {
            name: "faiss-cpu",
            package: "faiss-cpu",
            available: true,
            version: "1.7.4",
            required: true,
          },
          {
            name: "sentence-transformers",
            package: "sentence-transformers",
            available: true,
            version: "2.2.2",
            required: true,
          },
        ],
        fix_suggestions: [],
        ...overrides,
      },
    },
  });
}

describe("VectorDiagnosticsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("首次加载显示轻量诊断 (check_model=false)", async () => {
    mockDiagnostics();

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    expect(axios.get).toHaveBeenCalledWith("/references/vector-diagnostics", {
      params: { check_model: false },
    });
    expect(wrapper.text()).toContain("语义检索诊断");
    expect(wrapper.text()).toContain("1,500");
  });

  it("点击运行诊断调用 check_model=true", async () => {
    mockDiagnostics();
    mockDiagnostics({
      runtime: { model_checked: true, semantic_search_ready: true },
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    await wrapper.find('[aria-label="运行时诊断"]').trigger("click");
    await flushPromises();

    const calls = axios.get.mock.calls;
    const checkModelCall = calls.find(
      (c) => c[1] && c[1].params && c[1].params.check_model === true,
    );
    expect(checkModelCall).toBeTruthy();
  });

  it("降级状态显示修复建议和关键词降级徽标", async () => {
    mockDiagnostics({
      readiness: "degraded",
      degraded_to_keyword: true,
      degrade_reason: "模型未加载",
      fix_suggestions: [
        {
          severity: "error",
          title: "模型加载失败",
          detail: "无法加载 BGE-M3 模型",
          fix: "pip install sentence-transformers",
        },
      ],
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("降级");
    expect(wrapper.text()).toContain("当前使用关键词搜索");
    expect(wrapper.text()).toContain("降级原因");
    expect(wrapper.text()).toContain("模型未加载");
    expect(wrapper.text()).toContain("模型加载失败");
    expect(wrapper.text()).toContain("pip install sentence-transformers");
  });

  it("错误状态不泄露敏感信息", async () => {
    axios.get.mockRejectedValueOnce({
      response: {
        data: { detail: "服务不可用" },
      },
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    const errorText = wrapper.text();
    expect(errorText).toContain("加载诊断失败");
    expect(errorText).toContain("服务不可用");
    expect(errorText).not.toContain("api_key");
    expect(errorText).not.toContain("password");
    expect(errorText).not.toContain("secret");
  });

  it("显示运行时模型检查状态", async () => {
    mockDiagnostics({
      runtime: { model_checked: true, semantic_search_ready: false },
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("运行时模型检查");
  });

  it("未执行模型检查时显示未执行", async () => {
    mockDiagnostics({
      runtime: { model_checked: false, semantic_search_ready: false },
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("未执行");
  });

  it("状态指标显示关键词降级状态", async () => {
    mockDiagnostics({
      readiness: "ready",
      degraded_to_keyword: false,
    });

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("关键词降级");
    expect(wrapper.text()).toContain("否");
  });

  it("不在错误消息中暴露本地文件路径", async () => {
    axios.get.mockRejectedValueOnce(new Error("Network Error"));

    const wrapper = mount(VectorDiagnosticsPanel);
    await flushPromises();

    const errorText = wrapper.text();
    expect(errorText).not.toContain("C:\\");
    expect(errorText).not.toContain("/home/");
    expect(errorText).not.toContain("Users");
  });
});
