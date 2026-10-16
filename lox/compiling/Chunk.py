from typing import Any

from lox.compiling.OpCode import OpCode
from lox.Values import stringify

MAX_CONSTANTS = 256

OPERAND_COUNT = {
    OpCode.OP_CONSTANT: 1,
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

        if opcode == OpCode.OP_CONSTANT:
            index = self.bytes[offset + 1]
            text = f"{opcode}<{stringify(self.constants[index])}>"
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
