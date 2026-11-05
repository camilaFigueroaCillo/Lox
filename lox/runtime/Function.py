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
    def __init__(self, declaration: FunDeclarationStatement, closure: Environment, is_initializer: bool = False):
        self.declaration = declaration
        self.closure = closure
        self.is_initializer = is_initializer

    def arity(self) -> int:
        return len(self.declaration.parameters)

    def bind(self, instance) -> "Function":
        environment = Environment(enclosing=self.closure)
        environment.define("this", instance)
        return Function(self.declaration, environment, self.is_initializer)

    def call(self, interpreter, arguments: list) -> Any:
        environment = Environment(enclosing=self.closure)

        for parameter, argument in zip(self.declaration.parameters, arguments):
            environment.define(parameter.name, argument)

        try:
            interpreter.execute_block(self.declaration.body.statements, environment)
        except Return as returned:
            if self.is_initializer:
                return self.closure.get_at(0, "this")
            return returned.value

        if self.is_initializer:
            return self.closure.get_at(0, "this")

        return None

    def __str__(self) -> str:
        return f"<fn {self.declaration.name}>"
