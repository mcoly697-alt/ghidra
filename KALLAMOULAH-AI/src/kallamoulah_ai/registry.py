"""Small typed registry for pluggable runtime components."""

from __future__ import annotations

from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")


class Registry(Generic[T]):
    def __init__(self, component_kind: str) -> None:
        self.component_kind = component_kind
        self._components: dict[str, Callable[..., T]] = {}

    def register(self, name: str) -> Callable[[Callable[..., T]], Callable[..., T]]:
        if not name or name.strip() != name:
            raise ValueError("Registry names must be non-empty and trimmed")

        def decorator(factory: Callable[..., T]) -> Callable[..., T]:
            if name in self._components:
                raise ValueError(
                    f"{self.component_kind} already registered: {name}"
                )
            self._components[name] = factory
            return factory

        return decorator

    def create(self, name: str, *args: object, **kwargs: object) -> T:
        try:
            factory = self._components[name]
        except KeyError as error:
            raise ValueError(
                f"Unknown {self.component_kind}: {name}"
            ) from error
        return factory(*args, **kwargs)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._components))
