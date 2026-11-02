from lox.compiling.Function import Function
from lox.compiling.Upvalue import Upvalue


class Closure:
    def __init__(self, function: Function):
        self.function = function
        self.upvalues: list[Upvalue] = []

    def __str__(self) -> str:
        return str(self.function)