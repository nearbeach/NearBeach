"""Helper for tests that pick one item out of a list by a condition."""

from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")


def find_first(items: Iterable[T], predicate: Callable[[T], Any], description: str) -> T:
    """The first item the predicate accepts - fails the test with a readable message when there is none.

    A bare `next(generator)` raises StopIteration, which says nothing about what was missing (and is the
    pattern DeepSource flags as PTC-W0063).
    """
    items = list(items)
    try:
        return next(item for item in items if predicate(item))
    except StopIteration:
        raise AssertionError(f"No {description} found in {items!r}") from None
