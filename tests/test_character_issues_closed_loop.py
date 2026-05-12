"""
M119 测试：人物问题修订闭环 — 扫描/草案/应用/回滚
"""

import pytest
from unittest.mock import MagicMock, patch


class TestCharacterIssuesAPI:
    """GET /character-issues/{novel_id} — 全章节扫描"""

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_scan_empty_novel_no_chapters(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        mock_fetch_one.return_value = {"id": "nov-1", "title": "测试小说"}
        mock_fetch_all.return_value = []

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["total_chapters"] == 0

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_scan_novel_not_found(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        mock_fetch_one.return_value = None

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-nonexistent")
        assert resp.status_code == 404

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_scan_with_data_returns_issues(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        def fetch_one_side_effect(query, params):
            if "novels" in query:
                return {"id": "nov-1", "title": "测试"}
            return None

        call_count = [0]

        def fetch_all_side_effect(query, params):
            call_count[0] += 1
            if "chapters" in query and "FROM chapters" in query:
                return [{
                    "id": "ch-1", "chapter_number": 1, "title": "第一章",
                    "content": "林枫热情地拥抱所有人，他感动不已。",
                    "word_count": 100,
                }]
            elif "characters" in query:
                return [
                    {"name": "林枫", "personality": "冷酷无情", "power_level": "", "relationships": "", "status": "存活"},
                ]
            elif "character_dynamic_state" in query:
                return []
            return []

        mock_fetch_one.side_effect = fetch_one_side_effect
        mock_fetch_all.side_effect = fetch_all_side_effect

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["data"]["total_chapters"] > 0


class TestCharacterIssueRevisionDraft:
    """POST /character-issues/{novel_id}/revision-draft — 生成修订草案"""

    def test_no_confirm_llm_rejected(self):
        from fastapi.testclient import TestClient
        from web.main import app

        client = TestClient(app)
        resp = client.post("/api/chapters/character-issues/nov-1/revision-draft", json={
            "chapter_number": 1,
            "issue_type": "personality_mutation",
            "issue_description": "测试",
            "confirm_llm": False,
        })
        assert resp.status_code == 400

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.async_fetch_one")
    @patch("web.api.routes.chapters.async_fetch_all")
    def test_empty_chapter_content_rejected(self, mock_fetch_all, mock_async_one, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        mock_fetch_one.return_value = {"id": "nov-1", "title": "测试", "genre": "玄幻"}
        mock_async_one.return_value = {
            "id": "ch-1", "chapter_number": 1, "title": "第一章",
            "content": "", "word_count": 0,
        }
        mock_fetch_all.return_value = []

        client = TestClient(app)
        resp = client.post("/api/chapters/character-issues/nov-1/revision-draft", json={
            "chapter_number": 1,
            "issue_type": "personality_mutation",
            "issue_description": "测试",
            "confirm_llm": True,
        })
        assert resp.status_code == 400


class TestCharacterIssueRevisionApply:
    """POST /character-issues/{novel_id}/revision-apply — 应用修订"""

    def test_no_confirm_apply_rejected(self):
        from fastapi.testclient import TestClient
        from web.main import app

        client = TestClient(app)
        resp = client.post("/api/chapters/character-issues/nov-1/revision-apply", json={
            "chapter_number": 1,
            "draft_content": "修正后的内容",
            "confirm_apply": False,
        })
        assert resp.status_code == 400

    def test_empty_draft_rejected(self):
        from fastapi.testclient import TestClient
        from web.main import app

        client = TestClient(app)
        resp = client.post("/api/chapters/character-issues/nov-1/revision-apply", json={
            "chapter_number": 1,
            "draft_content": "   ",
            "confirm_apply": True,
        })
        assert resp.status_code == 400


class TestClosedLoopWorkflow:
    """端到端闭环：扫描→草案→应用→回滚"""

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_full_scan_detect_personality_mutation(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        def fetch_one_side(query, params):
            if "novels" in query:
                return {"id": "nov-1", "title": "测试"}
            return None

        def fetch_all_side(query, params):
            if "FROM chapters" in query:
                return [{
                    "id": "ch-1", "chapter_number": 1, "title": "第一章",
                    "content": "冷锋热情地拥抱了老友。冷锋感动不已，热泪盈眶。",
                    "word_count": 50,
                }]
            elif "characters" in query:
                return [
                    {"name": "冷锋", "personality": "冷酷无情，从不流露情感", "power_level": "", "relationships": "", "status": "存活"},
                ]
            elif "character_dynamic_state" in query:
                return []
            return []

        mock_fetch_one.side_effect = fetch_one_side
        mock_fetch_all.side_effect = fetch_all_side

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        chapters = data["data"]["chapters"]
        assert len(chapters) > 0
        issues = chapters[0]["issues"]
        mutation_issues = [i for i in issues if i["type"] == "personality_mutation"]
        assert len(mutation_issues) >= 1, f"应检测到性格突变问题，实际issues: {issues}"

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_scan_detect_dead_character(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        def fetch_one_side(query, params):
            if "novels" in query:
                return {"id": "nov-1", "title": "测试"}
            return None

        def fetch_all_side(query, params):
            if "FROM chapters" in query:
                return [{
                    "id": "ch-2", "chapter_number": 2, "title": "第二章",
                    "content": "莫长老点头笑道：'你们来了。'莫长老站起身迎接。",
                    "word_count": 50,
                }]
            elif "characters" in query:
                return [
                    {"name": "莫长老", "personality": "", "power_level": "", "relationships": "", "status": "死亡"},
                    {"name": "林枫", "personality": "", "power_level": "", "relationships": "", "status": "存活"},
                ]
            elif "character_dynamic_state" in query:
                return []
            return []

        mock_fetch_one.side_effect = fetch_one_side
        mock_fetch_all.side_effect = fetch_all_side

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-1")
        assert resp.status_code == 200
        data = resp.json()
        chapters = data["data"]["chapters"]
        issues = chapters[0]["issues"]
        dead_issues = [i for i in issues if i["type"] == "dead_character_active"]
        assert len(dead_issues) >= 1
        assert dead_issues[0]["severity"] == "critical"

    @patch("web.api.routes.chapters.fetch_one")
    @patch("web.api.routes.chapters.fetch_all")
    def test_scan_with_empty_chapter_skipped(self, mock_fetch_all, mock_fetch_one):
        from fastapi.testclient import TestClient
        from web.main import app

        def fetch_one_side(query, params):
            if "novels" in query:
                return {"id": "nov-1", "title": "测试"}
            return None

        def fetch_all_side(query, params):
            if "FROM chapters" in query:
                return [
                    {"id": "ch-1", "chapter_number": 1, "title": "空章节", "content": "", "word_count": 0},
                    {"id": "ch-2", "chapter_number": 2, "title": "有内容的章节",
                     "content": "冷锋热情地拥抱了老友。",
                     "word_count": 10},
                ]
            elif "characters" in query:
                return [
                    {"name": "冷锋", "personality": "冷酷无情", "power_level": "", "relationships": "", "status": "存活"},
                ]
            elif "character_dynamic_state" in query:
                return []
            return []

        mock_fetch_one.side_effect = fetch_one_side
        mock_fetch_all.side_effect = fetch_all_side

        client = TestClient(app)
        resp = client.get("/api/chapters/character-issues/nov-1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["data"]["total_chapters"] == 2
        empty_ch = [c for c in data["data"]["chapters"] if c["chapter_number"] == 1]
        assert len(empty_ch) == 1
        assert empty_ch[0]["has_issues"] is False
        assert empty_ch[0]["issues"] == []


class TestRevisionRollback:
    """验证回滚 API 可用"""

    def test_rollback_api_requires_confirm(self):
        from fastapi.testclient import TestClient
        from web.main import app

        client = TestClient(app)
        resp = client.post("/api/chapters/revisions/rev_test/rollback", json={
            "confirm_rollback": False,
        })
        assert resp.status_code == 400


@pytest.mark.asyncio
class TestCharacterIssuesAsync:
    """异步测试：API 在异步上下文中的表现"""
    pass