export function vectorDependencyPayload(overrides = {}) {
  return {
    name: "faiss-cpu",
    package: "faiss-cpu",
    available: true,
    version: "1.7.4",
    required: true,
    ...overrides,
  };
}

export function sentenceTransformersDependencyPayload(overrides = {}) {
  return vectorDependencyPayload({
    name: "sentence-transformers",
    package: "sentence-transformers",
    version: "2.2.2",
    ...overrides,
  });
}

export function vectorDiagnosticsPayload(overrides = {}) {
  return {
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
      vectorDependencyPayload(),
      sentenceTransformersDependencyPayload(),
    ],
    fix_suggestions: [],
    ...overrides,
  };
}
