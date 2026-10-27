from typing import Any

from lox.compiling.Chunk import Chunk
from lox.compiling.OpCode import OpCode
from lox.Errors import LoxRuntimeError
from lox.Values import is_equal, is_number, is_string, is_truthy, stringify

class VM():
    def __init__(self, trace: bool = False):
        self.stack: list[Any] = []
        self.ip = 0
        self.chunk: Chunk | None = None
        self.trace = trace
        self.traced: list[str] = []
        self.globals = {}

    def push(self, value: Any) -> None:
        self.stack.append(value)

    def pop(self) -> Any:
        if not self.stack:
            raise LoxRuntimeError("Stack underflow.", self.current_line())
        return self.stack.pop()

    def current_line(self) -> int | None:
        return self.chunk.line_at(self.ip - 1) if self.chunk else None

    def read_byte(self) -> int:
        byte = self.chunk.bytes[self.ip]
        self.ip += 1
        return byte

    def read_constant(self) -> Any:
        return self.chunk.constants[self.read_byte()]

    def run(self, chunk: Chunk) -> None:
        self.chunk = chunk
        self.ip = 0
        self.traced = []

        while self.ip < len(chunk.bytes):
            offset = self.ip
            instruction = self.read_byte()

            match instruction:
                case OpCode.OP_CONSTANT:
                    self.push(self.read_constant())

                case OpCode.OP_NIL:
                    self.push(None)

                case OpCode.OP_TRUE:
                    self.push(True)

                case OpCode.OP_FALSE:
                    self.push(False)

                case OpCode.OP_NEGATE:
                    value = self.pop()
                    self.check_numbers(value)
                    self.push(-value)

                case OpCode.OP_NOT:
                    self.push(not is_truthy(self.pop()))

                case OpCode.OP_ADD:
                    right, left = self.pop(), self.pop()
                    if not is_number(left, right) and not is_string(left, right):
                        raise LoxRuntimeError(
                            "Operands must be two numbers or two strings.", self.current_line()
                        )
                    self.push(left + right)

                case OpCode.OP_SUBTRACT:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left - right)

                case OpCode.OP_MULTIPLY:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left * right)

                case OpCode.OP_DIVIDE:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.check_non_zero(right)
                    self.push(left / right)

                case OpCode.OP_MODULO:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.check_non_zero(right)
                    self.push(left % right)

                case OpCode.OP_EQUAL:
                    right, left = self.pop(), self.pop()
                    self.push(is_equal(left, right))

                case OpCode.OP_GREATER:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left > right)

                case OpCode.OP_LESS:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left < right)

                case OpCode.OP_PRINT:
                    print(stringify(self.pop()))

                case OpCode.OP_POP:
                    self.pop()

                case OpCode.OP_DEFINE_GLOBAL:
                    name = self.read_constant()
                    self.globals[name] = self.pop()

                case OpCode.OP_GET_GLOBAL:
                    name = self.read_constant()
                    if name not in self.globals:
                        raise LoxRuntimeError(f"Undefined variable '{name}'.", self.current_line())
                    self.push(self.globals[name])

                case OpCode.OP_SET_GLOBAL:
                    name = self.read_constant()

                    if name not in self.globals:
                        raise LoxRuntimeError(f"Undefined variable '{name}'.", self.current_line())

                    self.globals[name] = self.stack[-1]

                case OpCode.OP_GET_LOCAL:
                    slot = self.read_byte()
                    self.push(self.stack[slot])

                case OpCode.OP_SET_LOCAL:
                    slot = self.read_byte()
                    self.stack[slot] = self.stack[-1]

                case OpCode.OP_RETURN:
                    return

                case _:
                    raise LoxRuntimeError(f"Unknown instruction: {instruction}", self.current_line())

            if self.trace:
                values = ", ".join(stringify(value) for value in self.stack)
                self.traced.append(f"{offset:04}| STACK [{values}]")

    def check_numbers(self, *values: Any) -> None:
        if is_number(*values):
            return
        if len(values) == 1:
            raise LoxRuntimeError("Operand must be a number.", self.current_line())
        raise LoxRuntimeError("Operands must be numbers.", self.current_line())

    def check_non_zero(self, value: Any) -> None:
        if value == 0:
            raise LoxRuntimeError("Division by zero.", self.current_line())
