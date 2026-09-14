import time
from typing import Any

from lox.runtime.Environment import Environment
from lox.parsing.Statement import FunDeclarationStatement

class Return(Exception):

    def __init__(self, value: Any = None):
        super().__init__(value)
        self.value = value

class Callable():
    def arity(self) -> int:
        raise NotImplementedError

    def call(self, interpreter, arguments: list) -> Any:
        raise NotImplementedError

class Function(Callable):
    def __init__(self, declaration: FunDeclarationStatement, closure: Environment):
        self.declaration = declaration
        self.closure = closure

    def arity(self) -> int:
        return len(self.declaration.parameters)

    def call(self, interpreter, arguments: list) -> Any:
        environment = Environment(enclosing=self.closure)

        for parameter, argument in zip(self.declaration.parameters, arguments):
            environment.define(parameter.name, argument)

        try:
            interpreter.execute_block(self.declaration.body.statements, environment)
        except Return as returned:
            return returned.value

        return None

    def __str__(self) -> str:
        return f"<fn {self.declaration.name}>"

class Clock(Callable):

    def arity(self) -> int:
        return 0

    def call(self, _interpreter, _arguments: list) -> float:
        return time.time()

    def __str__(self) -> str:
        return "<native fn>"
