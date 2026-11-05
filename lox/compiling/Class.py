from typing import Any

from lox.compiling.Closure import Closure

class LoxClass():
    def __init__(self, name: str):
        self.name = name
        self.methods: dict[str, Closure] = {}

    def __str__(self) -> str:
        return self.name

class LoxInstance():
    def __init__(self, klass: LoxClass):
        self.klass = klass
        self.fields: dict[str, Any] = {}

    def __str__(self) -> str:
        return f"{self.klass.name} instance"

class BoundMethod():
    def __init__(self, receiver: LoxInstance, method: Closure):
        self.receiver = receiver
        self.method = method

    def __str__(self) -> str:
        return str(self.method)
