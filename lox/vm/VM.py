from typing import Any

from lox.compiling.CallFrame import CallFrame
from lox.compiling.Closure import Closure
from lox.compiling.Upvalue import Upvalue
from lox.compiling.Function import Function
from lox.compiling.Chunk import Chunk
from lox.compiling.OpCode import OpCode
from lox.Errors import LoxRuntimeError
from lox.Natives import NATIVES, Native
from lox.Values import is_equal, is_number, is_string, is_truthy, stringify

class VM():
    def __init__(self, trace: bool = False):
        self.stack: list[Any] = []
        self.ip = 0
        self.chunk: Chunk | None = None
        self.trace = trace
        self.traced: list[str] = []
        self.frames: list[CallFrame] = []
        self.globals = {native.name: native for native in NATIVES}
        self.open_upvalues: list[Upvalue] = []

    def push(self, value: Any) -> None:
        self.stack.append(value)

    def peek(self, distance: int = 0) -> Any:
        if len(self.stack) <= distance:
            raise LoxRuntimeError("Stack underflow.", self.current_line())
        return self.stack[-1 - distance]

    def pop(self) -> Any:
        if not self.stack:
            raise LoxRuntimeError("Stack underflow.", self.current_line())
        return self.stack.pop()

    def current_line(self) -> int | None:
        if not self.frames:
            return None

        frame = self.frames[-1]
        return frame.function.chunk.line_at(frame.ip - 1)

    def read_byte(self) -> int:
        frame = self.frames[-1]
        byte = frame.closure.function.chunk.bytes[frame.ip]
        frame.ip += 1
        return byte

    def read_constant(self) -> Any:
        frame = self.frames[-1]
        return frame.function.chunk.constants[self.read_byte()]
    
    def read_short(self) -> int:
        high = self.read_byte()
        low = self.read_byte()
        return (high << 8) | low

    def run(self, chunk: Chunk) -> None:
        script = Function("<script>")
        script.chunk = chunk

        closure = Closure(script)

        self.frames = [
            CallFrame(
                closure=closure,
                ip=0,
                slot_start=0,
            )
        ]

        while self.frames:
            frame = self.frames[-1]
            offset = frame.ip
            instruction = frame.closure.function.chunk.bytes[offset]
            frame.ip = offset + 1

            match instruction:
                case OpCode.OP_GET_LOCAL:
                    slot = self.read_byte()
                    frame = self.frames[-1]
                    self.push(self.stack[frame.slot_start + slot])

                case OpCode.OP_CONSTANT:
                    self.push(self.read_constant())

                case OpCode.OP_JUMP_IF_FALSE:
                    offset = self.read_short()

                    if not is_truthy(self.stack[-1]):
                        self.frames[-1].ip += offset

                case OpCode.OP_POP:
                    self.pop()

                case OpCode.OP_LOOP:
                    offset = self.read_short()
                    self.frames[-1].ip -= offset

                case OpCode.OP_ADD:
                    right, left = self.pop(), self.pop()
                    if not is_number(left, right) and not is_string(left, right):
                        raise LoxRuntimeError(
                            "Operands must be two numbers or two strings.", self.current_line()
                        )
                    self.push(left + right)

                case OpCode.OP_LESS:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left < right)

                case OpCode.OP_CALL:
                    argument_count = self.read_byte()
                    self.call(argument_count)

                case OpCode.OP_RETURN:
                    result = self.pop()
                    frame = self.frames.pop()

                    self.close_upvalues(frame.slot_start)

                    callee_index = frame.slot_start - 1
                    del self.stack[callee_index:]

                    if not self.frames:
                        return

                    self.push(result)

                case OpCode.OP_SUBTRACT:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left - right)

                case OpCode.OP_GET_GLOBAL:
                    name = self.read_constant()
                    if name not in self.globals:
                        raise LoxRuntimeError(f"Undefined variable '{name}'.", self.current_line())
                    self.push(self.globals[name])

                case OpCode.OP_SET_LOCAL:
                    slot = self.read_byte()
                    frame = self.frames[-1]
                    self.stack[frame.slot_start + slot] = self.peek(0)

                case OpCode.OP_JUMP:
                    offset = self.read_short()
                    self.frames[-1].ip += offset

                case OpCode.OP_GREATER:
                    right, left = self.pop(), self.pop()
                    self.check_numbers(left, right)
                    self.push(left > right)

                case OpCode.OP_EQUAL:
                    right, left = self.pop(), self.pop()
                    self.push(is_equal(left, right))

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

                case OpCode.OP_PRINT:
                    print(stringify(self.pop()))

                case OpCode.OP_DEFINE_GLOBAL:
                    name = self.read_constant()
                    self.globals[name] = self.pop()

                case OpCode.OP_SET_GLOBAL:
                    name = self.read_constant()

                    if name not in self.globals:
                        raise LoxRuntimeError(f"Undefined variable '{name}'.", self.current_line())

                    self.globals[name] = self.stack[-1]

                case OpCode.OP_CLOSURE:
                    function_index = self.read_byte()

                    function = (
                        self.frames[-1]
                        .function.chunk.constants[function_index]
                    )

                    if not isinstance(function, Function):
                        raise LoxRuntimeError(
                            "Constant is not a function.",
                            self.current_line(),
                        )

                    closure = Closure(function)

                    for descriptor in function.upvalues:
                        is_local = self.read_byte()
                        index = self.read_byte()

                        if is_local:
                            location = self.frames[-1].slot_start + index
                            upvalue = self.capture_upvalue(location)
                        else:
                            upvalue = self.frames[-1].closure.upvalues[index]

                        closure.upvalues.append(upvalue)

                    self.push(closure)

                case OpCode.OP_GET_UPVALUE:
                    index = self.read_byte()
                    closure = self.frames[-1].closure
                    upvalue = closure.upvalues[index]
                    self.push(upvalue.get(self.stack))

                case OpCode.OP_SET_UPVALUE:
                    index = self.read_byte()
                    closure = self.frames[-1].closure
                    upvalue = closure.upvalues[index]
                    upvalue.set(self.stack, self.stack[-1])

                case OpCode.OP_CLOSE_UPVALUE:
                    self.close_upvalues(len(self.stack) - 1)
                    self.pop()

                case _:
                    raise LoxRuntimeError(f"Unknown instruction: {instruction}", self.current_line())

            if self.trace:
                values = ", ".join(stringify(value) for value in self.stack)
                self.traced.append(f"{offset:04}| STACK [{values}]")

    def call(self, argument_count: int) -> None:
        callee_index = len(self.stack) - argument_count - 1
        callee = self.stack[callee_index]

        if isinstance(callee, Native):
            if argument_count != callee.arity:
                raise LoxRuntimeError(
                    f"Expected {callee.arity} arguments but got {argument_count}.",
                    self.current_line(),
                )

            arguments = self.stack[callee_index + 1:]
            del self.stack[callee_index:]
            self.push(callee.call(arguments))
            return

        if not isinstance(callee, Closure):
            raise LoxRuntimeError(
                "Can only call functions and classes.",
                self.current_line(),
            )

        function = callee.function

        if argument_count != function.arity:
            raise LoxRuntimeError(
                f"Expected {function.arity} arguments but got {argument_count}.",
                self.current_line(),
            )

        frame = CallFrame(
            closure=callee,
            ip=0,
            slot_start=callee_index + 1,
        )

        self.frames.append(frame)

    def capture_upvalue(self, location: int) -> Upvalue:
        for upvalue in self.open_upvalues:
            if upvalue.location == location:
                return upvalue

        upvalue = Upvalue(location=location)
        self.open_upvalues.append(upvalue)
        return upvalue
    
    def close_upvalues(self, last_index: int) -> None:
        remaining = []

        for upvalue in self.open_upvalues:
            if (
                upvalue.location is not None
                and upvalue.location >= last_index
            ):
                upvalue.close(self.stack)
            else:
                remaining.append(upvalue)

        self.open_upvalues = remaining

    def check_numbers(self, *values: Any) -> None:
        if is_number(*values):
            return
        if len(values) == 1:
            raise LoxRuntimeError("Operand must be a number.", self.current_line())
        raise LoxRuntimeError("Operands must be numbers.", self.current_line())

    def check_non_zero(self, value: Any) -> None:
        if value == 0:
            raise LoxRuntimeError("Division by zero.", self.current_line())
