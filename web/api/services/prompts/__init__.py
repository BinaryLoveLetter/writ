"""Prompt模板体系 — 从子模块重导出所有公开名称。"""

from ._system import *  # noqa: F401,F403
from ._genres import *  # noqa: F401,F403
from ._rules import *  # noqa: F401,F403
from ._rhythms import *  # noqa: F401,F403
from ._chapter import *  # noqa: F401,F403
from ._observation import *  # noqa: F401,F403
from ._revision import *  # noqa: F401,F403
from ._assembler import *  # noqa: F401,F403
from ._presets import *  # noqa: F401,F403

__all__ = [
    "CACHE_BOUNDARY",
    "STATIC_SYSTEM_PROMPT",
    "SYSTEM_PROMPT_LOW_AI",
    "GENRE_RULES",
    "GENRE_KEYWORDS",
    "detect_genre",
    "get_genre_rules_block",
    "GOLDEN_THREE_RULES",
    "CHAPTER_SELF_CHECK_RULES",
    "LONG_SERIAL_RULES",
    "CHAPTER_RHYTHM_TEMPLATES",
    "THRILL_TYPES",
    "detect_chapter_rhythm",
    "get_rhythm_template_block",
    "CHAPTER_STATIC_PREFIX",
    "CHAPTER_DYNAMIC_TEMPLATE",
    "CHAPTER_GENERATION_PROMPT",
    "CHAPTER_SELF_CHECK_PROMPT",
    "OBSERVATION_STATIC_PREFIX",
    "OBSERVATION_CHAPTER_SELF_CHECK_RULES",
    "OBSERVATION_SELF_CHECK_PROMPT",
    "CONTINUATION_PROMPT",
    "CONSISTENCY_CHECK_PROMPT",
    "HUMANIZE_PROMPT",
    "OUTLINE_GENERATION_PROMPT",
    "PromptAssembler",
    "WORLD_SETTING_TEMPLATES",
    "WRITING_STYLE_PRESETS",
    "CHARACTER_TEMPLATES",
    "PLOT_STRUCTURE_TEMPLATES",
    "VOLUME_STRUCTURE_PRESETS",
    "THRILL_DENSITY_PRESETS",
    "QUALITY_THRESHOLD_PRESETS",
    "EXPORT_FORMATS",
    "get_all_presets",
    "DEFAULT_OBSERVATION_CONCEPT_CARDS",
    "build_observation_case_outline_preset",
]
