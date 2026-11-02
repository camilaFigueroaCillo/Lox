from dataclasses import dataclass
from typing import Any

@dataclass
class Upvalue:
    location: int | None
    closed: Any = None

    def get(self, stack: list[Any]) -> Any:
        if self.location is None:
            return self.closed
        return stack[self.location]

    def set(self, stack: list[Any], value: Any) -> None:
        if self.location is None:
            self.closed = value
        else:
            stack[self.location] = value

    def close(self, stack: list[Any]) -> None:
        if self.location is not None:
            self.closed = stack[self.location]
            self.location = None