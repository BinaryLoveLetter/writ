import pytest

from web.api.services.chapter_engine import ChapterGenerationEngine
from web.api.services.chapter_plot_repetition import build_plot_repetition_prompt, check_plot_repetition


class FakeLLM:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def async_generate_json(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def _context_with_summaries():
    return {
        "truth_files": {
            "compact_memory": {
                "chapter_summaries": [
                    {"chapter": 1, "summary": "林轩进入密室，发现旧信。"},
                    {"chapter": 2, "summary": "苏婉破解机关，众人脱险。"},
                ]
            }
        }
    }


def test_build_plot_repetition_prompt_limits_outline_and_summaries():
    prompt = build_plot_repetition_prompt("旧信" * 300, 3, _context_with_summaries()["truth_files"]["compact_memory"]["chapter_summaries"])

    assert "新章节大纲（第3章）" in prompt
    assert "第1章：林轩进入密室" in prompt
    assert "第2章：苏婉破解机关" in prompt
    assert ("旧信" * 251) not in prompt


@pytest.mark.asyncio
async def test_check_plot_repetition_formats_llm_results():
    llm = FakeLLM([
        {"chapter": 1, "description": "同样是进入密室发现旧信"},
        "ignored",
    ])

    result = await check_plot_repetition(
        "主角再次进入密室并发现旧信",
        3,
        _context_with_summaries(),
        llm,
        novel_id="novel-1",
    )

    assert result == ["与第1章重复：同样是进入密室发现旧信"]
    assert llm.calls[0]["max_tokens"] == 300
    assert llm.calls[0]["temperature"] == 0.1
    assert llm.calls[0]["affinity_key"] == "novel_novel-1"


@pytest.mark.asyncio
async def test_check_plot_repetition_skips_missing_inputs():
    llm = FakeLLM([{"chapter": 1, "description": "不会调用"}])

    assert await check_plot_repetition("", 3, _context_with_summaries(), llm, novel_id="novel-1") == []
    assert await check_plot_repetition("有大纲", 3, {}, llm, novel_id="novel-1") == []
    assert llm.calls == []


@pytest.mark.asyncio
async def test_legacy_engine_plot_repetition_entrypoint_still_delegates():
    class FakeRouter:
        def __init__(self, llm):
            self.llm = llm

        def get_client(self, route):
            assert route == "plot_repetition_check"
            return self.llm

    class FakeConfig:
        novel_id = "novel-legacy"

    llm = FakeLLM([{"chapter": 2, "description": "机关脱险重复"}])
    engine = ChapterGenerationEngine.__new__(ChapterGenerationEngine)
    engine.llm_router = FakeRouter(llm)
    engine.config = FakeConfig()

    result = await engine._check_plot_repetition("再次破解机关脱险", 4, _context_with_summaries())

    assert result == ["与第2章重复：机关脱险重复"]
    assert llm.calls[0]["affinity_key"] == "novel_novel-legacy"
