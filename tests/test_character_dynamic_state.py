"""
M117 测试：人物动态状态 — 提取、存储、API
"""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock


class TestDynamicStateExtraction:
    def test_extract_with_known_character(self):
        from web.api.services.chapter_memory_extractors import extract_dynamic_character_states

        content = "林枫来到武王府，他心中充满了愤怒。这一战让他突破了瓶颈，决定前往天元城。"

        with patch('web.api.services.chapter_memory_extractors.fetch_all') as mock_fetch_all, \
             patch('web.api.services.chapter_memory_extractors.fetch_one') as mock_fetch_one, \
             patch('web.api.services.chapter_memory_extractors.execute_query') as mock_exec:

            mock_fetch_all.return_value = [{"id": "char-1", "name": "林枫"}]
            mock_fetch_one.side_effect = None

            extract_dynamic_character_states("nov-1", 5, content)

            mock_exec.assert_called_once()
            call_args = mock_exec.call_args[0][1]
            assert call_args[0] == "nov-1"
            assert call_args[1] == "char-1"
            assert call_args[2] == "林枫"
            assert call_args[3] == 5

    def test_extract_no_characters_in_content(self):
        from web.api.services.chapter_memory_extractors import extract_dynamic_character_states

        content = "夜色如水，月光洒落大地。"

        with patch('web.api.services.chapter_memory_extractors.fetch_all') as mock_fetch_all, \
             patch('web.api.services.chapter_memory_extractors.execute_query') as mock_exec:

            mock_fetch_all.return_value = [{"id": "char-1", "name": "林枫"}]

            extract_dynamic_character_states("nov-1", 3, content)

            mock_exec.assert_not_called()

    def test_extract_no_change_skip_insert(self):
        from web.api.services.chapter_memory_extractors import extract_dynamic_character_states

        content = "林枫站在原地，心情平静。"

        with patch('web.api.services.chapter_memory_extractors.fetch_all') as mock_fetch_all, \
             patch('web.api.services.chapter_memory_extractors.fetch_one') as mock_fetch_one, \
             patch('web.api.services.chapter_memory_extractors.execute_query') as mock_exec:

            mock_fetch_all.return_value = [{"id": "char-1", "name": "林枫"}]
            mock_fetch_one.side_effect = [
                {"emotional_state": "平静"},
                {"id": 1},
            ]

            extract_dynamic_character_states("nov-1", 5, content)

            mock_exec.assert_not_called()

    def test_extract_emotion_ability_changes(self):
        from web.api.services.chapter_memory_extractors import extract_dynamic_character_states

        content = "秦雨在战斗中受了重伤，她感到极度悲伤。"

        with patch('web.api.services.chapter_memory_extractors.fetch_all') as mock_fetch_all, \
             patch('web.api.services.chapter_memory_extractors.fetch_one') as mock_fetch_one, \
             patch('web.api.services.chapter_memory_extractors.execute_query') as mock_exec:

            mock_fetch_all.return_value = [{"id": "char-2", "name": "秦雨"}]
            mock_fetch_one.side_effect = None

            extract_dynamic_character_states("nov-1", 10, content)

            mock_exec.assert_called_once()
            call_args = mock_exec.call_args[0][1]
            assert call_args[6] == "悲伤"
            assert call_args[7] == "受伤"

    def test_extract_empty_content(self):
        from web.api.services.chapter_memory_extractors import extract_dynamic_character_states

        with patch('web.api.services.chapter_memory_extractors.fetch_all') as mock_fetch_all, \
             patch('web.api.services.chapter_memory_extractors.execute_query') as mock_exec:

            mock_fetch_all.return_value = [{"id": "char-1", "name": "林枫"}]

            extract_dynamic_character_states("nov-1", 1, "")
            mock_exec.assert_not_called()


class TestCharacterStatusTable:
    def test_table_exists(self):
        from web.database import init_db
        import sqlite3
        import tempfile
        import os

        db_path = os.path.join(tempfile.gettempdir(), "test_char_status.db")
        try:
            from web.database import DB_PATH as orig_db, _local
            import web.database
            web.database.DB_PATH = db_path
            web.database._local.db_connection = None
            init_db()

            conn = sqlite3.connect(db_path)
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='character_dynamic_state'"
            )
            rows = cursor.fetchall()
            conn.close()
            assert len(rows) >= 1
        finally:
            if web.database._local.db_connection is not None:
                try:
                    web.database._local.db_connection.close()
                except Exception:
                    pass
                web.database._local.db_connection = None
            web.database.DB_PATH = orig_db
            try:
                if os.path.exists(db_path):
                    os.remove(db_path)
            except PermissionError:
                pass


class TestStatusAPI:
    @pytest.mark.asyncio
    async def test_get_status_empty_novel(self):
        from web.api.routes.characters import get_character_status_summary

        with patch('web.api.routes.characters.async_fetch_all', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = []
            result = await get_character_status_summary("empty-novel")
            assert result["success"] is True
            assert result["data"] == []

    @pytest.mark.asyncio
    async def test_get_status_with_data(self):
        with patch('web.api.routes.characters.async_fetch_all', new_callable=AsyncMock) as mock_fetch_all, \
             patch('web.api.routes.characters.async_fetch_one', new_callable=AsyncMock) as mock_fetch_one:

            mock_fetch_all.return_value = [
                {"id": "char-1", "name": "林枫", "role": "protagonist"},
            ]
            mock_fetch_one.return_value = {
                "current_goal": "前往天元城", "location": "武王府",
                "emotional_state": "愤怒", "ability_status": "突破",
                "relationship_changes": "结盟", "chapter_number": 5,
                "source": "auto_extracted", "created_at": "2026-05-13T00:00:00",
            }

            from web.api.routes.characters import get_character_status_summary
            result = await get_character_status_summary("nov-1")

            assert result["success"] is True
            assert len(result["data"]) == 1
            ch = result["data"][0]
            assert ch["name"] == "林枫"
            assert ch["has_dynamic_status"] is True
            assert ch["status"]["current_goal"] == "前往天元城"
            assert ch["status"]["location"] == "武王府"
            assert ch["status"]["emotional_state"] == "愤怒"
            assert ch["status"]["ability_status"] == "突破"
            assert ch["status"]["relationship_changes"] == "结盟"

    @pytest.mark.asyncio
    async def test_get_status_no_dynamic_data(self):
        with patch('web.api.routes.characters.async_fetch_all', new_callable=AsyncMock) as mock_fetch_all, \
             patch('web.api.routes.characters.async_fetch_one', new_callable=AsyncMock) as mock_fetch_one:

            mock_fetch_all.return_value = [
                {"id": "char-2", "name": "秦雨", "role": "supporting"},
            ]
            mock_fetch_one.return_value = None

            from web.api.routes.characters import get_character_status_summary
            result = await get_character_status_summary("nov-1")

            ch = result["data"][0]
            assert ch["has_dynamic_status"] is False
            assert ch["status"] == {}


class TestManualStatusUpdate:
    @pytest.mark.asyncio
    async def test_update_nonexistent_character(self):
        from web.api.routes.characters import set_manual_character_status
        from fastapi import HTTPException

        with patch('web.api.routes.characters.async_fetch_one', new_callable=AsyncMock) as mock_fetch:
            mock_fetch.return_value = None

            try:
                await set_manual_character_status("nonexistent", {"chapter_number": 1})
                assert False, "should raise 404"
            except HTTPException as e:
                assert e.status_code == 404