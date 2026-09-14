from typing import Any, Optional

from lox.Errors import LoxRuntimeError

class Environment():

    def __init__(self, enclosing: Optional["Environment"] = None):
        self.enclosing = enclosing
        self.values: dict[str, Any] = {}

    def define(self, name: str, value: Any) -> None:
        self.values[name] = value

    def get(self, name: str, line: int | None = None) -> Any:
        if name in self.values:
            return self.values[name]

        if self.enclosing is not None:
            return self.enclosing.get(name, line)

        raise LoxRuntimeError(f"Undefined variable '{name}'.", line)

    def ancestor(self, distance: int) -> "Environment":
        environment = self
        for _ in range(distance):
            environment = environment.enclosing
        return environment

    def get_at(self, distance: int, name: str) -> Any:
        return self.ancestor(distance).values[name]

    def assign_at(self, distance: int, name: str, value: Any) -> None:
        self.ancestor(distance).values[name] = value

    def assign(self, name: str, value: Any, line: int | None = None) -> None:
        if name in self.values:
            self.values[name] = value
            return

        if self.enclosing is not None:
            self.enclosing.assign(name, value, line)
            return

        raise LoxRuntimeError(f"Undefined variable '{name}'.", line)
