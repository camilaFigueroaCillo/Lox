import time
from typing import Any, Callable

class Native():
    def __init__(self, name: str, arity: int, function: Callable[[list], Any]):
        self.name = name
        self.arity = arity
        self.function = function

    def call(self, arguments: list) -> Any:
        return self.function(arguments)

    def __str__(self) -> str:
        return "<native fn>"

NATIVES = [
    Native("clock", 0, lambda _arguments: time.time()),
]
