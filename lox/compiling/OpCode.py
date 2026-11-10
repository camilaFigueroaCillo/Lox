from enum import IntEnum

class OpCode(IntEnum):
    OP_CONSTANT = 0
    OP_NIL = 1
    OP_TRUE = 2
    OP_FALSE = 3
    OP_NEGATE = 4
    OP_NOT = 5
    OP_ADD = 6
    OP_SUBTRACT = 7
    OP_MULTIPLY = 8
    OP_DIVIDE = 9
    OP_MODULO = 10
    OP_EQUAL = 11
    OP_GREATER = 12
    OP_LESS = 13
    OP_PRINT = 14
    OP_POP = 15
    OP_DEFINE_GLOBAL = 16
    OP_GET_GLOBAL = 17
    OP_SET_GLOBAL = 18
    OP_GET_LOCAL = 19
    OP_SET_LOCAL = 20
    OP_JUMP = 21
    OP_JUMP_IF_FALSE = 22
    OP_LOOP = 23
    OP_CLOSURE = 24
    OP_CALL = 25
    OP_GET_UPVALUE = 26
    OP_SET_UPVALUE = 27
    OP_CLOSE_UPVALUE = 28
    OP_RETURN = 29
    OP_CLASS = 30
    OP_INHERIT = 31
    OP_METHOD = 32
    OP_GET_PROPERTY = 33
    OP_SET_PROPERTY = 34
    OP_GET_SUPER = 35
    OP_DUP = 36

    def __str__(self) -> str:
        return self.name
