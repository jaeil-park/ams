"""목록 API 공통 정렬.

화면의 열 머리글을 누르면 `?sort=<필드>&order=asc|desc` 로 요청이 온다.
허용 목록(fields)에 있는 필드만 정렬에 쓰고, 모르는 값은 무시하고 기본 정렬을 쓴다.
같은 값끼리는 tiebreak 순으로 고정해서 페이지를 넘겨도 순서가 흔들리지 않게 한다.
"""
from typing import Any, Mapping, Sequence


def order_by_clause(sort: str | None, order: str | None, fields: Mapping[str, Any],
                    default: Sequence[Any], tiebreak: Sequence[Any] = ()) -> list[Any]:
    col = fields.get(sort or "")
    if col is None:
        return list(default)
    primary = col.desc() if order == "desc" else col.asc()
    return [primary.nulls_last(), *tiebreak]
