from typing import Any, Optional

from lox.Errors import LoxRuntimeError
from lox.runtime.Function import Callable, Function

class LoxClass(Callable):
    def __init__(self, name: str, superclass: Optional["LoxClass"], methods: dict[str, Function]):
        self.name = name
        self.superclass = superclass
        self.methods = methods

    def find_method(self, name: str) -> Function | None:
        if name in self.methods:
            return self.methods[name]

        if self.superclass is not None:
            return self.superclass.find_method(name)

        return None

    def arity(self) -> int:
        initializer = self.find_method("init")
        if initializer is None:
            return 0
        return initializer.arity()

    def call(self, interpreter, arguments: list) -> "LoxInstance":
        instance = LoxInstance(self)

        initializer = self.find_method("init")
        if initializer is not None:
            initializer.bind(instance).call(interpreter, arguments)

        return instance

    def __str__(self) -> str:
        return self.name

class LoxInstance():
    def __init__(self, klass: LoxClass):
        self.klass = klass
        self.fields: dict[str, Any] = {}

    def get(self, name: str, line: int | None = None) -> Any:
        if name in self.fields:
            return self.fields[name]

        method = self.klass.find_method(name)
        if method is not None:
            return method.bind(self)

        raise LoxRuntimeError(f"Undefined property '{name}'.", line)

    def set(self, name: str, value: Any) -> None:
        self.fields[name] = value

    def __str__(self) -> str:
        return f"{self.klass.name} instance"
