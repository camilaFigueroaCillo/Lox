from typing import Any

from lox.compiling.OpCode import OpCode
from lox.Values import stringify

MAX_CONSTANTS = 256

OPERAND_COUNT = {
    OpCode.OP_CONSTANT: 1,
    OpCode.OP_DEFINE_GLOBAL: 1,
    OpCode.OP_GET_GLOBAL: 1,
    OpCode.OP_SET_GLOBAL: 1,
    OpCode.OP_GET_LOCAL: 1,
    OpCode.OP_SET_LOCAL: 1,
    OpCode.OP_CLOSURE: 1,
    OpCode.OP_CLASS: 1,
    OpCode.OP_METHOD: 1,
    OpCode.OP_GET_PROPERTY: 1,
    OpCode.OP_SET_PROPERTY: 1,
    OpCode.OP_GET_SUPER: 1,
    OpCode.OP_CALL: 1,
    OpCode.OP_GET_UPVALUE: 1,
    OpCode.OP_SET_UPVALUE: 1,
    OpCode.OP_JUMP: 2,
    OpCode.OP_JUMP_IF_FALSE: 2,
    OpCode.OP_LOOP: 2,
}

class Chunk():
    def __init__(self):
        self.bytes = bytearray()
        self.constants: list[Any] = []
        self.lines: list[int | None] = []

    def write(self, byte: int, line: int | None = None) -> None:
        self.bytes.append(byte)
        self.lines.append(line)

    def add_constant(self, value: Any) -> int:
        self.constants.append(value)
        return len(self.constants) - 1

    def line_at(self, offset: int) -> int | None:
        if 0 <= offset < len(self.lines):
            return self.lines[offset]
        return None

    def instruction_at(self, offset: int) -> tuple[str, int]:
        opcode = OpCode(self.bytes[offset])
        operands = OPERAND_COUNT.get(opcode, 0)

        if opcode is OpCode.OP_CLOSURE:
            function = self.constants[self.bytes[offset + 1]]
            text = f"{opcode}<{stringify(function)}>"
            return text, offset + 2 + 2 * len(function.upvalues)

        if opcode in (
            OpCode.OP_CONSTANT,
            OpCode.OP_DEFINE_GLOBAL,
            OpCode.OP_GET_GLOBAL,
            OpCode.OP_SET_GLOBAL,
            OpCode.OP_CLOSURE,
            OpCode.OP_CLASS,
            OpCode.OP_METHOD,
            OpCode.OP_GET_PROPERTY,
            OpCode.OP_SET_PROPERTY,
            OpCode.OP_GET_SUPER,
        ):
            index = self.bytes[offset + 1]
            text = f"{opcode}<{stringify(self.constants[index])}>"
        elif opcode in (OpCode.OP_GET_LOCAL, OpCode.OP_SET_LOCAL):
            slot = self.bytes[offset + 1]
            text = f"{opcode}<{slot}>"
        elif opcode in (OpCode.OP_JUMP, OpCode.OP_JUMP_IF_FALSE, OpCode.OP_LOOP):
            high = self.bytes[offset + 1]
            low = self.bytes[offset + 2]
            jump = (high << 8) | low

            target = offset + 3 + jump
            text = f"{opcode} -> {target:04}"
        else:
            text = str(opcode)

        return text, offset + 1 + operands
    
    def disassemble(self) -> list[str]:
        listing = []
        offset = 0
        while offset < len(self.bytes):
            text, next_offset = self.instruction_at(offset)
            listing.append(f"{offset:04}| {text}")
            offset = next_offset
        return listing

    def raw_bytes(self) -> list[str]:
        bits = [format(byte, "08b") for byte in self.bytes]
        return [" ".join(bits[i:i + 5]) for i in range(0, len(bits), 5)]
