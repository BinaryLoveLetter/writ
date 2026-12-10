"""Compatibility facade over the current longform memory system."""

from __future__ import annotations

from typing import Any

from web.api.services.memory_system import NovelMemorySystem

from .budget import TokenBudgetManager


class LongformMemoryFacade:
    """Stable boundary for generation-facing memory operations.

    This intentionally exposes only the operations used by chapter generation.
    Admin/debug routes may still inspect legacy truth files directly during the
    migration, but new generation code should use this facade.
    """

    def __init__(self, novel_id: str):
        self.novel_id = novel_id
        self._legacy = NovelMemorySystem(novel_id)

    async def initialize_if_needed(self, novel_data: dict, characters: list[dict]) -> None:
        if not self._legacy.get_all_truth_files():
            await self._legacy.init_truth_files(novel_data, characters)

    async def init_truth_files(
        self,
        novel_data: dict,
        characters: list[dict],
        outline: str = "",
    ) -> None:
        await self._legacy.init_truth_files(novel_data, characters, outline=outline)

    async def build_generation_context(
        self,
        chapter_number: int,
        *,
        include_vector_recall: bool = True,
    ) -> dict[str, Any]:
        return await self._legacy.build_context(
            chapter_number,
            include_vector_recall=include_vector_recall,
        )

    async def build_context(
        self,
        chapter_number: int,
        *,
        include_vector_recall: bool = True,
    ) -> dict[str, Any]:
        return await self.build_generation_context(
            chapter_number,
            include_vector_recall=include_vector_recall,
        )

    async def post_chapter_update(self, chapter_number: int, chapter_content: str) -> None:
        await self._legacy.post_chapter_update(chapter_number, chapter_content)

    async def update_speech_samples(self, chapter_number: int, chapter_content: str) -> None:
        await self._legacy.update_speech_samples(chapter_number, chapter_content)

    def get_all_truth_files(self) -> dict[str, dict]:
        return self._legacy.get_all_truth_files()

    def record_revision(self, chapter_number: int, patches: list, mode: str = "patch") -> None:
        self._legacy.record_revision(chapter_number, patches, mode=mode)

    @staticmethod
    def format_truth_files_for_prompt(
        truth_files: dict,
        budget_manager: TokenBudgetManager | None = None,
    ) -> dict[str, str]:
        return NovelMemorySystem.format_truth_files_for_prompt(
            truth_files,
            budget_manager=budget_manager,
        )


def create_longform_memory(novel_id: str) -> LongformMemoryFacade:
    return LongformMemoryFacade(novel_id)
