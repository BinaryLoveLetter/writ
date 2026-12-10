"""统一外部参考模式，并兼容旧小说保存的逗号分隔 ID。"""

from typing import List, Literal, Optional, Union, cast


ReferenceMode = Literal["auto", "manual", "off"]


def normalize_reference_ids(value: Optional[Union[str, List[str]]]) -> List[str]:
    """去除空项和重复项，保留用户顺序，最多取三本。"""
    values = value.split(",") if isinstance(value, str) else value or []
    result = []
    for item in values:
        reference_id = item.strip()
        if reference_id and reference_id not in result:
            result.append(reference_id)
        if len(result) == 3:
            break
    return result


def resolve_reference_mode(
    mode: Optional[str], reference_ids: Optional[Union[str, List[str]]] = None
) -> ReferenceMode:
    """显式选择优先；旧数据有选书时为手动，否则沿用自动参考。"""
    if mode in ("auto", "manual", "off"):
        return cast(ReferenceMode, mode)
    if mode is None or mode == "":
        return "manual" if normalize_reference_ids(reference_ids) else "auto"
    raise ValueError("无效的参考模式，请选择自动参考、手动参考或不使用参考")
