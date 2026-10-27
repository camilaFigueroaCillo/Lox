from enum import IntEnum
from operator import index

from lox.compiling.Chunk import Chunk, MAX_CONSTANTS
from lox.compiling.OpCode import OpCode
from lox.scanning.Token import Token
from lox.scanning.TokenType import TokenType
from lox.compiling.CompilerContext import Local
from lox.compiling.CompilerContext import CompilerContext

class Precedence(IntEnum):
    NONE = 0
    ASSIGNMENT = 1
    OR = 2
    AND = 3
    EQUALITY = 4
    COMPARISON = 5
    TERM = 6
    FACTOR = 7
    UNARY = 8
    CALL = 9
    PRIMARY = 10

class Compiler():
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0
        self.chunk = Chunk()
        self.context = CompilerContext()

        self.rules = {
            TokenType.LEFT_PAREN: (self.grouping, None, Precedence.NONE),
            TokenType.MINUS: (self.unary, self.binary, Precedence.TERM),
            TokenType.PLUS: (None, self.binary, Precedence.TERM),
            TokenType.SLASH: (None, self.binary, Precedence.FACTOR),
            TokenType.STAR: (None, self.binary, Precedence.FACTOR),
            TokenType.PERCENT: (None, self.binary, Precedence.FACTOR),
            TokenType.BANG: (self.unary, None, Precedence.NONE),
            TokenType.BANG_EQUAL: (None, self.binary, Precedence.EQUALITY),
            TokenType.EQUAL_EQUAL: (None, self.binary, Precedence.EQUALITY),
            TokenType.GREATER: (None, self.binary, Precedence.COMPARISON),
            TokenType.GREATER_EQUAL: (None, self.binary, Precedence.COMPARISON),
            TokenType.LESS: (None, self.binary, Precedence.COMPARISON),
            TokenType.LESS_EQUAL: (None, self.binary, Precedence.COMPARISON),
            TokenType.NUMBER: (self.number, None, Precedence.NONE),
            TokenType.STRING: (self.string, None, Precedence.NONE),
            TokenType.TRUE: (self.literal, None, Precedence.NONE),
            TokenType.FALSE: (self.literal, None, Precedence.NONE),
            TokenType.IDENTIFIER: (self.variable, None, Precedence.NONE),
            TokenType.NIL: (self.literal, None, Precedence.NONE),
        }

    def compile(self) -> Chunk:
        while not self.is_at_end():
            self.statement()

        self.emit(OpCode.OP_RETURN)
        return self.chunk

    def peek(self) -> Token:
        return self.tokens[self.position]

    def previous(self) -> Token:
        return self.tokens[self.position - 1]

    def is_at_end(self) -> bool:
        return self.peek().token_type == TokenType.EOF

    def advance(self) -> Token:
        if not self.is_at_end():
            self.position += 1
        return self.previous()

    def check(self, token_type: TokenType) -> bool:
        return self.peek().token_type == token_type

    def match(self, token_type: TokenType) -> bool:
        if not self.check(token_type):
            return False
        self.advance()
        return True

    def consume(self, token_type: TokenType, message: str) -> Token:
        if self.check(token_type):
            return self.advance()
        raise SyntaxError(f"[line {self.peek().line}] {message}")

    def rule_for(self, token_type: TokenType) -> tuple:
        return self.rules.get(token_type, (None, None, Precedence.NONE))

    def emit(self, byte: int, line: int | None = None) -> None:
        self.chunk.write(byte, line if line is not None else self.previous().line)

    def emit_constant(self, value, line: int | None = None) -> None:
        index = self.chunk.add_constant(value)
        if index >= MAX_CONSTANTS:
            raise SyntaxError(f"[line {self.previous().line}] Too many constants in one chunk.")
        self.emit(OpCode.OP_CONSTANT, line)
        self.emit(index, line)

    def statement(self) -> None:
        if self.match(TokenType.PRINT):
            self.print_statement()
        elif self.match(TokenType.VAR):
            self.var_declaration()
        elif self.match(TokenType.LEFT_BRACE):
            self.block_statement()
        else:
            self.expression_statement()

    def print_statement(self) -> None:
        line = self.previous().line
        self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after value.")
        self.emit(OpCode.OP_PRINT, line)

    def var_declaration(self) -> None:
        name_token = self.consume(TokenType.IDENTIFIER, "Expected variable name.")
        name = name_token.raw_lexeme

        if self.match(TokenType.EQUAL):
            self.expression()
        else:
            self.emit(OpCode.OP_NIL, name_token.line)

        self.consume(TokenType.SEMICOLON, "Expected ';' after variable declaration.")
        
        index = self.chunk.add_constant(name)

        if index >= MAX_CONSTANTS:
            raise SyntaxError(
                f"[line {name_token.line}] Too many constants in one chunk."
            )

        self.emit(OpCode.OP_DEFINE_GLOBAL, name_token.line)
        self.emit(index, name_token.line)

    def block_statement(self) -> None:
        self.context.begin_scope()

        while (
            not self.check(TokenType.RIGHT_BRACE)
            and not self.is_at_end()
        ):
            self.statement()

        self.consume(
            TokenType.RIGHT_BRACE,
            "Expected '}' after block."
        )

        count = self.context.end_scope()

        for _ in range(count):
            self.emit(OpCode.OP_POP)

    def expression_statement(self) -> None:
        line = self.peek().line
        self.expression()
        self.consume(TokenType.SEMICOLON, "Expected ';' after expression.")
        self.emit(OpCode.OP_POP, line)

    def expression(self) -> None:
        self.parse_precedence(Precedence.ASSIGNMENT)

    def parse_precedence(self, precedence: Precedence) -> None:
        self.advance()

        prefix, _, _ = self.rule_for(self.previous().token_type)
        if prefix is None:
            raise SyntaxError(f"[line {self.previous().line}] Expected expression.")
        prefix()

        while precedence <= self.rule_for(self.peek().token_type)[2]:
            self.advance()
            _, infix, _ = self.rule_for(self.previous().token_type)
            infix()

    def number(self) -> None:
        self.emit_constant(self.previous().literal)

    def string(self) -> None:
        self.emit_constant(self.previous().literal)

    def variable(self) -> None:
        name = self.previous()
        identifier = name.raw_lexeme

        resolved = self.context.resolve_local(identifier)

        if resolved is not None:
            slot, local = resolved

            if not local.initialized:
                raise SyntaxError(
                    f"[line {name.line}] Can't read local variable "
                    "in its own initializer."
                )

            if self.match(TokenType.EQUAL):
                self.expression()
                self.emit(OpCode.OP_SET_LOCAL, name.line)
                self.emit(slot, name.line)
            else:
                self.emit(OpCode.OP_GET_LOCAL, name.line)
                self.emit(slot, name.line)

            return

        # La variable no es local: se trata como global.
        if self.match(TokenType.EQUAL):
            self.expression()

            index = self.chunk.add_constant(identifier)
            if index >= MAX_CONSTANTS:
                raise SyntaxError(
                    f"[line {name.line}] Too many constants in one chunk."
                )

            self.emit(OpCode.OP_SET_GLOBAL, name.line)
            self.emit(index, name.line)
        else:
            index = self.chunk.add_constant(identifier)
            if index >= MAX_CONSTANTS:
                raise SyntaxError(
                    f"[line {name.line}] Too many constants in one chunk."
                )

            self.emit(OpCode.OP_GET_GLOBAL, name.line)
            self.emit(index, name.line)

    def literal(self) -> None:
        match self.previous().token_type:
            case TokenType.TRUE:
                self.emit(OpCode.OP_TRUE)
            case TokenType.FALSE:
                self.emit(OpCode.OP_FALSE)
            case TokenType.NIL:
                self.emit(OpCode.OP_NIL)

    def grouping(self) -> None:
        self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after expression.")

    def unary(self) -> None:
        operator = self.previous()
        self.parse_precedence(Precedence.UNARY)

        if operator.token_type == TokenType.MINUS:
            self.emit(OpCode.OP_NEGATE, operator.line)
        else:
            self.emit(OpCode.OP_NOT, operator.line)

    def binary(self) -> None:
        operator = self.previous()
        precedence = self.rule_for(operator.token_type)[2]
        self.parse_precedence(Precedence(precedence + 1))

        line = operator.line
        match operator.token_type:
            case TokenType.PLUS:
                self.emit(OpCode.OP_ADD, line)
            case TokenType.MINUS:
                self.emit(OpCode.OP_SUBTRACT, line)
            case TokenType.STAR:
                self.emit(OpCode.OP_MULTIPLY, line)
            case TokenType.SLASH:
                self.emit(OpCode.OP_DIVIDE, line)
            case TokenType.PERCENT:
                self.emit(OpCode.OP_MODULO, line)
            case TokenType.EQUAL_EQUAL:
                self.emit(OpCode.OP_EQUAL, line)
            case TokenType.BANG_EQUAL:
                self.emit(OpCode.OP_EQUAL, line)
                self.emit(OpCode.OP_NOT, line)
            case TokenType.GREATER:
                self.emit(OpCode.OP_GREATER, line)
            case TokenType.GREATER_EQUAL:
                self.emit(OpCode.OP_LESS, line)
                self.emit(OpCode.OP_NOT, line)
            case TokenType.LESS:
                self.emit(OpCode.OP_LESS, line)
            case TokenType.LESS_EQUAL:
                self.emit(OpCode.OP_GREATER, line)
                self.emit(OpCode.OP_NOT, line)

    def is_local(self, identifier: str) -> bool:
        for local in reversed(self.context.locals):
            if local.name == identifier:
                return True
        return False