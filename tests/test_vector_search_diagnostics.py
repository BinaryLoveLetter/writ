import os

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, PropertyMock


class TestSafeIndexDir:
    def test_returns_relative_path_when_inside_project_root(self):
        from web.api.services.vector_search import _safe_index_dir
        result = _safe_index_dir()
        assert isinstance(result, str)
        assert result != ""
        assert not Path(result).is_absolute()


class TestGetIndexStats:
    def test_index_dir_is_safe_path(self):
        from web.api.services.vector_search import get_index_stats
        with patch('web.api.services.vector_search._faiss_index', MagicMock(ntotal=42)), \
             patch('web.api.services.vector_search._index_type', 'Flat'), \
             patch('web.api.services.vector_search._bge_model', None), \
             patch('web.api.services.vector_search._load_index', MagicMock()), \
             patch('web.api.services.vector_search.get_semantic_runtime_status', return_value={
                 'model_checked': False, 'semantic_search_ready': False
             }):
            stats = get_index_stats()
            index_dir = stats.get('index_dir', '')
            assert index_dir == 'data/vector_index' or not Path(index_dir).is_absolute()

    def test_all_safe_fields_present(self):
        from web.api.services.vector_search import get_index_stats
        with patch('web.api.services.vector_search._faiss_index', MagicMock(ntotal=0)), \
             patch('web.api.services.vector_search._index_type', 'Flat'), \
             patch('web.api.services.vector_search._bge_model', None), \
             patch('web.api.services.vector_search._load_index', MagicMock()), \
             patch('web.api.services.vector_search.get_semantic_runtime_status', return_value={
                 'model_checked': False, 'semantic_search_ready': False
             }):
            stats = get_index_stats()
            required_keys = {'total_vectors', 'index_type', 'index_dir', 'embedding_model', 'model_backend', 'device', 'runtime'}
            assert required_keys.issubset(set(stats.keys()))

    def test_no_sensitive_paths_in_response(self):
        from web.api.services.vector_search import get_index_stats
        with patch('web.api.services.vector_search._faiss_index', MagicMock(ntotal=0)), \
             patch('web.api.services.vector_search._index_type', 'Flat'), \
             patch('web.api.services.vector_search._bge_model', None), \
             patch('web.api.services.vector_search._load_index', MagicMock()), \
             patch('web.api.services.vector_search.get_semantic_runtime_status', return_value={
                 'model_checked': False, 'semantic_search_ready': False
             }):
            stats = get_index_stats()
            index_dir = stats.get('index_dir', '')
            assert '\\' not in index_dir
            import os
            assert 'dev' not in index_dir.lower()

    def test_missing_index_dependency_returns_degraded_stats(self):
        from web.api.services.vector_search import get_vector_diagnostics
        with patch(
            'web.api.services.vector_search._load_index',
            side_effect=ModuleNotFoundError("No module named 'faiss'"),
        ), patch('web.api.services.vector_search._faiss_index', None):
            stats = get_vector_diagnostics(check_model=False)
            assert stats["total_vectors"] == 0
            assert stats["semantic_search_ready"] is False
            assert stats["degraded_to_keyword"] is True
            assert stats["index_load_error"]
            assert "faiss" in stats["degrade_reason"]


class TestGetSemanticRuntimeStatus:
    def test_lightweight_check_no_model(self):
        from web.api.services.vector_search import get_semantic_runtime_status
        result = get_semantic_runtime_status(check_model=False)
        assert isinstance(result, dict)
        assert 'model_checked' in result
        assert result['model_checked'] is False

    @pytest.mark.slow
    @pytest.mark.skipif(
        os.environ.get("RUN_OPTIONAL_SEMANTIC_MODEL_CHECK") != "1",
        reason="optional embedding model runtime loads native dependencies; enable explicitly with RUN_OPTIONAL_SEMANTIC_MODEL_CHECK=1",
    )
    def test_full_check_attempts_model_load(self):
        from web.api.services.vector_search import get_semantic_runtime_status
        result = get_semantic_runtime_status(check_model=True)
        assert isinstance(result, dict)
        assert 'model_checked' in result
        assert 'semantic_search_ready' in result


class TestEmbeddingShapeNormalization:
    def test_flagembedding_single_result_is_normalized_to_2d_rows(self, monkeypatch):
        import numpy as np
        from web.api.services import vector_search

        class FakeFlagModel:
            def encode(self, texts, max_length=512):
                assert texts == ["玄幻"]
                return {"dense_vecs": np.array([0.1, 0.2, 0.3], dtype=np.float32)}

        monkeypatch.setattr(
            vector_search,
            "_get_bge_model",
            lambda: {"type": "flag", "model": FakeFlagModel(), "device": "cpu"},
        )

        embeddings = vector_search.get_embeddings(["玄幻"])

        assert len(embeddings) == 1
        assert embeddings[0] == pytest.approx([0.1, 0.2, 0.3])

    def test_flagembedding_batch_result_keeps_one_row_per_text(self, monkeypatch):
        import numpy as np
        from web.api.services import vector_search

        class FakeFlagModel:
            def encode(self, texts, max_length=512):
                assert texts == ["玄幻", "修仙"]
                return {"dense_vecs": np.array([[0.1, 0.2], [0.3, 0.4]], dtype=np.float32)}

        monkeypatch.setattr(
            vector_search,
            "_get_bge_model",
            lambda: {"type": "flag", "model": FakeFlagModel(), "device": "cpu"},
        )

        embeddings = vector_search.get_embeddings(["玄幻", "修仙"])

        assert len(embeddings) == 2
        assert embeddings[0] == pytest.approx([0.1, 0.2])
        assert embeddings[1] == pytest.approx([0.3, 0.4])


class TestVectorDiagnosticsRoute:
    def _auth_headers(self, monkeypatch):
        token = "vector-diagnostics-admin-token"
        monkeypatch.setattr("web.main.AUTH_TOKEN", token)
        monkeypatch.setattr("web.main.ADMIN_TOKEN", token)
        monkeypatch.setattr("web.api.routes.references.ADMIN_TOKEN", token)
        return {"Authorization": f"Bearer {token}"}

    def test_vector_diagnostics_route_returns_metadata_only(self, monkeypatch, isolated_database):
        from fastapi.testclient import TestClient
        from web.main import app
        headers = self._auth_headers(monkeypatch)

        def fake_diagnostics(check_model=False):
            assert check_model is True
            return {
                "readiness": "degraded",
                "total_vectors": 12,
                "index_dir": "data/vector_index",
                "degraded_to_keyword": True,
                "degrade_reason": "embedding model has not been runtime-checked",
                "runtime": {"model_checked": True, "semantic_search_ready": False},
                "dependencies": [],
                "fix_suggestions": [],
            }

        monkeypatch.setattr(
            "web.api.services.vector_search.get_comprehensive_diagnostics",
            fake_diagnostics,
        )

        with TestClient(app) as client:
            response = client.get("/api/references/vector-diagnostics?check_model=true", headers=headers)

        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        assert payload["content_included"] is False
        assert payload["data"]["readiness"] == "degraded"
        assert payload["data"]["index_dir"] == "data/vector_index"
        rendered = str(payload)
        assert "C:\\" not in rendered
        assert "/home/" not in rendered
        assert "PRIVATE_TOKEN" not in rendered
        assert "Authorization" not in rendered

    def test_vector_diagnostics_route_error_is_sanitized(self, monkeypatch, isolated_database):
        from fastapi.testclient import TestClient
        from web.main import app
        headers = self._auth_headers(monkeypatch)

        def fail_diagnostics(check_model=False):
            raise RuntimeError("C:\\Users\\private\\secret PRIVATE_TOKEN_SHOULD_NEVER_APPEAR")

        monkeypatch.setattr(
            "web.api.services.vector_search.get_comprehensive_diagnostics",
            fail_diagnostics,
        )

        with TestClient(app) as client:
            response = client.get("/api/references/vector-diagnostics", headers=headers)

        assert response.status_code == 500
        detail = response.json()["detail"]
        assert detail == "获取诊断信息失败"
        assert "C:\\" not in detail
        assert "PRIVATE_TOKEN" not in detail
