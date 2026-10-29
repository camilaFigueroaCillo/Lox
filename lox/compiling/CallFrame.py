from dataclasses import dataclass
from lox.compiling.Closure import Closure
from lox.compiling.Function import Function


@dataclass
class CallFrame:
    closure: Closure
    ip: int
    slot_start: int

    @property
    def function(self) -> Function:
        return self.closure.function