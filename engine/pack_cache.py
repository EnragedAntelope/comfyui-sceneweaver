"""Remember what a function of a genre pack answers.

Most of what the engine asks a pack has one answer for as long as the pack lives: what its
rules bind to, whether a place can hold a body. A pack is frozen, but it is keyed by identity
rather than by slug or by value: ``user_options`` and the tests build modified packs that
share a slug, and comparing two packs would cost more than the answer.
"""
from __future__ import annotations

from functools import wraps
from typing import Any, Callable


def per_pack(limit: int) -> "Callable[[Callable[..., Any]], Callable[..., Any]]":
    """Cache ``function(pack, *args)``, for hashable ``args``, in a table of ``limit`` entries.

    The pack is held beside its answer, so a recycled ``id`` is never taken for another pack,
    and a full table is emptied rather than grown. Callers share the answer: return something
    nobody writes to, and only decorate a function that reads nothing but its arguments.
    """
    def decorate(function: "Callable[..., Any]") -> "Callable[..., Any]":
        table: "dict[tuple, tuple[Any, Any]]" = {}

        @wraps(function)
        def cached(pack: Any, *args: Any) -> Any:
            key = (id(pack), *args)
            entry = table.get(key)
            if entry is not None and entry[0] is pack:
                return entry[1]
            answer = function(pack, *args)
            if len(table) >= limit:
                table.clear()
            table[key] = (pack, answer)
            return answer

        cached.table = table  # type: ignore[attr-defined]
        return cached

    return decorate
