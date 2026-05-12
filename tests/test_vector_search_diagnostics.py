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


class TestGetSemanticRuntimeStatus:
    def test_lightweight_check_no_model(self):
        from web.api.services.vector_search import get_semantic_runtime_status
        result = get_semantic_runtime_status(check_model=False)
        assert isinstance(result, dict)
        assert 'model_checked' in result
        assert result['model_checked'] is False

    @pytest.mark.slow
    def test_full_check_attempts_model_load(self):
        from web.api.services.vector_search import get_semantic_runtime_status
        result = get_semantic_runtime_status(check_model=True)
        assert isinstance(result, dict)
        assert 'model_checked' in result
        assert 'semantic_search_ready' in result