"""Tiny in-process cache for read-heavy queries."""

from typing import Callable, Hashable, TypeVar

T = TypeVar("T")

_store: dict[Hashable, object] = {}


def cached(key: Hashable, compute: Callable[[], T]) -> T:
    if key not in _store:
        _store[key] = compute()
    return _store[key]  # type: ignore[return-value]


def clear() -> None:
    _store.clear()
