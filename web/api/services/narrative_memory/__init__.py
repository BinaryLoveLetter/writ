"""Facade layer for longform memory services.

New generation code should depend on this package instead of importing
``memory_system.NovelMemorySystem`` directly. The current implementation is a
compatibility facade over the legacy HEMA memory system; later Narrative OS
phases can replace internals behind these contracts.
"""

from .facade import LongformMemoryFacade, create_longform_memory
from .budget import TokenBudgetManager

__all__ = ["LongformMemoryFacade", "TokenBudgetManager", "create_longform_memory"]
