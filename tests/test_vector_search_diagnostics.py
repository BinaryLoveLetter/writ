def test_semantic_runtime_status_reports_model_load_failure(monkeypatch):
    from web.api.services import vector_search

    monkeypatch.setattr(vector_search, "_bge_model", None)

    def fail_model_load():
        raise ModuleNotFoundError("Could not import module 'PreTrainedModel'.")

    monkeypatch.setattr(vector_search, "_get_bge_model", fail_model_load)

    status = vector_search.get_semantic_runtime_status(check_model=True)

    assert status["model_checked"] is True
    assert status["semantic_search_ready"] is False
    assert status["model_status"] == "unavailable"
    assert status["error_type"] == "ModuleNotFoundError"
    assert "PreTrainedModel" in status["error"]
    assert "torchvision" in status["operator_action"]
    assert any(item["name"] == "sentence_transformers" for item in status["dependencies"])


def test_semantic_runtime_status_redacts_key_like_errors(monkeypatch):
    from web.api.services import vector_search

    monkeypatch.setattr(vector_search, "_bge_model", None)
    secret_prefix = "sk" + "-cp" + "-"

    def fail_with_secret():
        raise RuntimeError(f"provider failed with {secret_prefix}testsecretvalue123456")

    monkeypatch.setattr(vector_search, "_get_bge_model", fail_with_secret)

    status = vector_search.get_semantic_runtime_status(check_model=True)

    assert secret_prefix not in status["error"]
    assert "[REDACTED]" in status["error"]


def test_semantic_search_api_falls_back_to_keyword_metadata(monkeypatch):
    from web.api.routes import references
    from web.api.services import vector_search

    def fail_semantic_search(**_kwargs):
        raise ModuleNotFoundError("Could not import module 'PreTrainedModel'.")

    def fake_keyword_search(**kwargs):
        assert kwargs["query"] == "cultivation sect"
        assert kwargs["limit"] == 2
        return [
            {
                "id": "ref-1",
                "title": "Keyword fallback",
                "relevance_score": 0.8,
            }
        ]

    monkeypatch.setattr(vector_search, "semantic_search", fail_semantic_search)
    monkeypatch.setattr(
        vector_search,
        "get_vector_diagnostics",
        lambda check_model=False: {
            "semantic_search_ready": False,
            "degraded_to_keyword": True,
            "degrade_reason": "embedding model has not been runtime-checked",
            "runtime": {"model_status": "not_checked"},
        },
    )
    monkeypatch.setattr(references, "smart_search_references", fake_keyword_search)

    response = references.semantic_search_api(
        request=references.SemanticSearchRequest(query="cultivation sect", top_k=2)
    )

    assert response["success"] is True
    assert response["data"][0]["id"] == "ref-1"
    assert response["meta"]["search_mode"] == "keyword"
    assert response["meta"]["degraded_to_keyword"] is True
    assert response["meta"]["content_included"] is False
    assert "PreTrainedModel" in response["meta"]["degrade_reason"]
