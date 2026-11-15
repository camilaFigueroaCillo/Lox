from enum import IntEnum
from operator import index


from lox.compiling.UpvalueDescriptor import UpvalueDescriptor
from lox.compiling.Function import Function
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

COMPOUND_ASSIGNMENT_OPCODES = {
    TokenType.PLUS_EQUAL: OpCode.OP_ADD,
    TokenType.MINUS_EQUAL: OpCode.OP_SUBTRACT,
    TokenType.STAR_EQUAL: OpCode.OP_MULTIPLY,
    TokenType.SLASH_EQUAL: OpCode.OP_DIVIDE,
    TokenType.PERCENT_EQUAL: OpCode.OP_MODULO,
}

class ClassContext():
    def __init__(self, enclosing: 'ClassContext | None' = None):
        self.enclosing = enclosing
        self.has_superclass = False

class Compiler():
    def __init__(self, tokens: list[Token], position: int = 0, function: Function | None = None, enclosing: 'Compiler | None' = None,): 
        self.tokens = tokens
        self.position = position
        self.function = function
        self.enclosing = enclosing
        self.current_class: ClassContext | None = None
        self.is_initializer = False

        self.chunk = function.chunk if function is not None else Chunk()

        self.context = CompilerContext()

        if function is not None:
            self.context.begin_scope()

        self.rules = {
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
            TokenType.AND: (None, self.logical_and, Precedence.AND),
            TokenType.OR: (None, self.logical_or, Precedence.OR),
            TokenType.NUMBER: (self.number, None, Precedence.NONE),
            TokenType.STRING: (self.string, None, Precedence.NONE),
            TokenType.TRUE: (self.literal, None, Precedence.NONE),
            TokenType.FALSE: (self.literal, None, Precedence.NONE),
            TokenType.IDENTIFIER: (self.variable, None, Precedence.NONE),
            TokenType.NIL: (self.literal, None, Precedence.NONE),
            TokenType.LEFT_PAREN: (self.grouping, self.call, Precedence.CALL),
            TokenType.DOT: (None, self.dot, Precedence.CALL),
            TokenType.THIS: (self.this_expression, None, Precedence.NONE),
            TokenType.SUPER: (self.super_expression, None, Precedence.NONE),
        }

    def compile(self) -> Chunk:
        while not self.is_at_end():
            self.statement()

        self.emit(OpCode.OP_NIL)
        self.emit(OpCode.OP_RETURN)

        return self.chunk

    def compile_function_body(self) -> None:
        while (not self.check(TokenType.RIGHT_BRACE) and not self.is_at_end()):
            self.statement()

        closing_brace = self.consume(
            TokenType.RIGHT_BRACE,
            "Expected '}' after function body.",
        )

        self.emit_implicit_return_value(closing_brace.line)
        self.emit(OpCode.OP_RETURN, closing_brace.line)

    def emit_implicit_return_value(self, line: int | None = None) -> None:
        if self.is_initializer:
            self.emit(OpCode.OP_GET_LOCAL, line)
            self.emit(0, line)
        else:
            self.emit(OpCode.OP_NIL, line)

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

    def match_compound_assignment(self) -> OpCode | None:
        opcode = COMPOUND_ASSIGNMENT_OPCODES.get(self.peek().token_type)
        if opcode is not None:
            self.advance()
        return opcode

    def consume(self, token_type: TokenType, message: str) -> Token:
        if self.check(token_type):
            return self.advance()
        raise SyntaxError(f"[line {self.peek().line}] {message}")

    def rule_for(self, token_type: TokenType) -> tuple:
        return self.rules.get(token_type, (None, None, Precedence.NONE))

    def emit(self, byte: int, line: int | None = None) -> None:
        self.chunk.write(byte, line if line is not None else self.previous().line)

    def make_constant(self, value, line: int | None = None) -> int:
        index = self.chunk.add_constant(value)
        if index >= MAX_CONSTANTS:
            raise SyntaxError(f"[line {line}] Too many constants in one chunk.")
        return index

    def emit_constant(self, value, line: int | None = None) -> None:
        index = self.chunk.add_constant(value)
        if index >= MAX_CONSTANTS:
            raise SyntaxError(f"[line {self.previous().line}] Too many constants in one chunk.")
        self.emit(OpCode.OP_CONSTANT, line)
        self.emit(index, line)

    def named_variable(self, name: str, line: int | None = None) -> None:
        resolved = self.context.resolve_local(name)

        if resolved is not None:
            slot, _ = resolved
            self.emit(OpCode.OP_GET_LOCAL, line)
            self.emit(slot, line)
            return

        upvalue = self.resolve_upvalue(name)

        if upvalue is not None:
            self.emit(OpCode.OP_GET_UPVALUE, line)
            self.emit(upvalue, line)
            return

        self.emit(OpCode.OP_GET_GLOBAL, line)
        self.emit(self.make_constant(name, line), line)

    def emit_jump(self, opcode: OpCode, line: int | None = None) -> int:
        self.emit(opcode, line)
        self.emit(0xFF, line)
        self.emit(0xFF, line)

        return len(self.chunk.bytes) - 2
    
    def emit_loop(self, loop_start: int, line: int | None = None) -> None:
        self.emit(OpCode.OP_LOOP, line)

        offset = len(self.chunk.bytes) - loop_start + 2

        if offset > 0xFFFF:
            raise SyntaxError(f"[line {self.previous().line}] Loop body too large.")

        self.emit((offset >> 8) & 0xFF, line)
        self.emit(offset & 0xFF, line)

    def patch_jump(self, offset: int) -> None:
        jump = len(self.chunk.bytes) - offset - 2

        if jump > 0xFFFF:
            raise SyntaxError(f"[line {self.previous().line}] Too much code to jump over.")

        self.chunk.bytes[offset] = (jump >> 8) & 0xFF
        self.chunk.bytes[offset + 1] = jump & 0xFF

    def add_upvalue(self, index: int, is_local: bool) -> int:
        assert self.function is not None

        for i, upvalue in enumerate(self.function.upvalues):
            if upvalue.index == index and upvalue.is_local == is_local:
                return i

        if len(self.function.upvalues) >= 256:
            raise SyntaxError(
                f"[line {self.previous().line}] Too many closure variables."
            )

        self.function.upvalues.append(
            UpvalueDescriptor(index=index, is_local=is_local)
        )

        return len(self.function.upvalues) - 1
    
    def resolve_upvalue(self, name: str) -> int | None:
        if self.enclosing is None:
            return None

        resolved = self.enclosing.context.resolve_local(name)

        if resolved is not None:
            local_index, local = resolved

            if not local.initialized:
                raise SyntaxError(
                    f"[line {self.previous().line}] "
                    "Can't read local variable in its own initializer."
                )

            local.is_captured = True
            return self.add_upvalue(local_index, is_local=True)

        enclosing_upvalue = self.enclosing.resolve_upvalue(name)

        if enclosing_upvalue is not None:
            return self.add_upvalue(
                enclosing_upvalue,
                is_local=False,
            )

        return None

    def statement(self) -> None:
        if self.match(TokenType.PRINT):
            self.print_statement()
        elif self.match(TokenType.VAR):
            self.var_declaration()
        elif self.match(TokenType.LEFT_BRACE):
            self.block_statement()
        elif self.match(TokenType.IF):
            self.if_statement()
        elif self.match(TokenType.WHILE):
            self.while_statement()
        elif self.match(TokenType.FOR):
            self.for_statement()
        elif self.match(TokenType.FUN):
            self.function_declaration()
        elif self.match(TokenType.CLASS):
            self.class_declaration()
        elif self.match(TokenType.RETURN):
            self.return_statement()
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

        if self.context.scope_depth > 0:
            self.context.declare(name)

            if self.match(TokenType.EQUAL):
                self.expression()
            else:
                self.emit(OpCode.OP_NIL, name_token.line)

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after variable declaration.",
            )

            self.context.mark_initialized()
            return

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

        removed = self.context.end_scope()

        for local in removed:
            if local.is_captured:
                self.emit(OpCode.OP_CLOSE_UPVALUE)
            else:
                self.emit(OpCode.OP_POP)

    def if_statement(self) -> None:
        line = self.previous().line

        self.consume(TokenType.LEFT_PAREN, "Expected '(' after 'if'.")
        self.expression()
        self.consume(TokenType.RIGHT_PAREN, "Expected ')' after condition.")

        then_jump = self.emit_jump(OpCode.OP_JUMP_IF_FALSE, line)

        self.emit(OpCode.OP_POP, line)
        self.statement()

        else_jump = self.emit_jump(OpCode.OP_JUMP, line)

        self.patch_jump(then_jump)
        self.emit(OpCode.OP_POP, line)

        if self.match(TokenType.ELSE):
            self.statement()

        self.patch_jump(else_jump)

    def while_statement(self) -> None:
        line = self.previous().line

        loop_start = len(self.chunk.bytes)

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after 'while'.",
        )

        self.expression()

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after condition.",
        )

        exit_jump = self.emit_jump(
            OpCode.OP_JUMP_IF_FALSE,
            line,
        )

        self.emit(OpCode.OP_POP, line)
        self.statement()

        self.emit_loop(loop_start, line)
        self.patch_jump(exit_jump)
        self.emit(OpCode.OP_POP, line)

    def for_statement(self) -> None:
        self.context.begin_scope()
        line = self.previous().line

        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after 'for'.",
        )

        if self.match(TokenType.SEMICOLON):
            pass
        elif self.match(TokenType.VAR):
            self.var_declaration()
        else:
            self.expression_statement()

        loop_start = len(self.chunk.bytes)
        exit_jump = None

        if not self.match(TokenType.SEMICOLON):
            self.expression()

            self.consume(
                TokenType.SEMICOLON,
                "Expected ';' after loop condition.",
            )

            exit_jump = self.emit_jump(
                OpCode.OP_JUMP_IF_FALSE,
                line,
            )

            self.emit(OpCode.OP_POP, line)

        if not self.match(TokenType.RIGHT_PAREN):
            body_jump = self.emit_jump(
                OpCode.OP_JUMP,
                line,
            )

            increment_start = len(self.chunk.bytes)

            self.expression()
            self.emit(OpCode.OP_POP, line)

            self.consume(
                TokenType.RIGHT_PAREN,
                "Expected ')' after for clauses.",
            )

            self.emit_loop(loop_start, line)
            loop_start = increment_start
            self.patch_jump(body_jump)

        self.statement()
        self.emit_loop(loop_start, line)

        if exit_jump is not None:
            self.patch_jump(exit_jump)
            self.emit(OpCode.OP_POP, line)

        removed = self.context.end_scope()

        for local in removed:
            if local.is_captured:
                self.emit(OpCode.OP_CLOSE_UPVALUE, line)
            else:
                self.emit(OpCode.OP_POP, line)

    def compile_function(self, name: str, line: int | None, is_method: bool, is_initializer: bool) -> None:
        self.consume(
            TokenType.LEFT_PAREN,
            "Expected '(' after function name.",
        )

        parameters: list[Token] = []

        if not self.check(TokenType.RIGHT_PAREN):
            while True:
                if len(parameters) >= 255:
                    raise SyntaxError(
                        f"[line {self.peek().line}] "
                        "Can't have more than 255 parameters."
                    )

                parameter = self.consume(
                    TokenType.IDENTIFIER,
                    "Expected parameter name.",
                )
                parameters.append(parameter)

                if not self.match(TokenType.COMMA):
                    break

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after parameters.",
        )

        self.consume(
            TokenType.LEFT_BRACE,
            "Expected '{' before function body.",
        )

        function = Function(name)
        function.arity = len(parameters)

        function_compiler = Compiler(
            self.tokens,
            position=self.position,
            function=function,
            enclosing=self,
        )
        function_compiler.current_class = self.current_class
        function_compiler.is_initializer = is_initializer

        if is_method:
            function_compiler.context.declare("this")
            function_compiler.context.mark_initialized()

        for parameter in parameters:
            function_compiler.context.declare(
                parameter.raw_lexeme
            )
            function_compiler.context.mark_initialized()

        function_compiler.compile_function_body()

        self.position = function_compiler.position

        self.emit(OpCode.OP_CLOSURE, line)
        self.emit(self.make_constant(function, line), line)

        for upvalue in function.upvalues:
            self.emit(1 if upvalue.is_local else 0, line)
            self.emit(upvalue.index, line)

    def function_declaration(self) -> None:
        name_token = self.consume(
            TokenType.IDENTIFIER,
            "Expected function name.",
        )
        name = name_token.raw_lexeme

        self.compile_function(name, name_token.line, is_method=False, is_initializer=False)

        self.emit(OpCode.OP_DEFINE_GLOBAL, name_token.line)
        self.emit(self.make_constant(name, name_token.line), name_token.line)

    def method(self) -> None:
        name_token = self.consume(
            TokenType.IDENTIFIER,
            "Expected method name.",
        )
        name = name_token.raw_lexeme

        self.compile_function(name, name_token.line, is_method=True, is_initializer=(name == "init"))

        self.emit(OpCode.OP_METHOD, name_token.line)
        self.emit(self.make_constant(name, name_token.line), name_token.line)

    def class_declaration(self) -> None:
        name_token = self.consume(TokenType.IDENTIFIER, "Expected class name.")
        name = name_token.raw_lexeme
        line = name_token.line

        self.emit(OpCode.OP_CLASS, line)
        self.emit(self.make_constant(name, line), line)

        if self.context.scope_depth > 0:
            self.context.declare(name)
            self.context.mark_initialized()
        else:
            self.emit(OpCode.OP_DEFINE_GLOBAL, line)
            self.emit(self.make_constant(name, line), line)

        enclosing_class = self.current_class
        self.current_class = ClassContext(enclosing_class)

        if self.match(TokenType.LESS):
            superclass_token = self.consume(TokenType.IDENTIFIER, "Expected superclass name.")

            if superclass_token.raw_lexeme == name:
                raise SyntaxError(
                    f"[line {superclass_token.line}] A class can't inherit from itself."
                )

            self.named_variable(superclass_token.raw_lexeme, superclass_token.line)

            self.context.begin_scope()
            self.context.declare("super")
            self.context.mark_initialized()

            self.named_variable(name, line)
            self.emit(OpCode.OP_INHERIT, superclass_token.line)

            self.current_class.has_superclass = True

        self.named_variable(name, line)

        self.consume(TokenType.LEFT_BRACE, "Expected '{' before class body.")

        while not self.check(TokenType.RIGHT_BRACE) and not self.is_at_end():
            self.method()

        self.consume(TokenType.RIGHT_BRACE, "Expected '}' after class body.")

        self.emit(OpCode.OP_POP, line)

        if self.current_class.has_superclass:
            for local in self.context.end_scope():
                if local.is_captured:
                    self.emit(OpCode.OP_CLOSE_UPVALUE, line)
                else:
                    self.emit(OpCode.OP_POP, line)

        self.current_class = enclosing_class

    def return_statement(self) -> None:
        line = self.previous().line

        if self.function is None:
            raise SyntaxError(f"[line {line}] Can't return from top-level code.")

        if self.match(TokenType.SEMICOLON):
            self.emit_implicit_return_value(line)
        else:
            if self.is_initializer:
                raise SyntaxError(
                    f"[line {line}] Can't return a value from an initializer."
                )
            self.expression()
            self.consume(TokenType.SEMICOLON, "Expected ';' after return value.")

        self.emit(OpCode.OP_RETURN)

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

            compound = self.match_compound_assignment()

            if compound is not None:
                self.emit(OpCode.OP_GET_LOCAL, name.line)
                self.emit(slot, name.line)
                self.expression()
                self.emit(compound, name.line)
                self.emit(OpCode.OP_SET_LOCAL, name.line)
                self.emit(slot, name.line)
            elif self.match(TokenType.EQUAL):
                self.expression()
                self.emit(OpCode.OP_SET_LOCAL, name.line)
                self.emit(slot, name.line)
            else:
                self.emit(OpCode.OP_GET_LOCAL, name.line)
                self.emit(slot, name.line)

            return

        upvalue = self.resolve_upvalue(identifier)

        if upvalue is not None:
            compound = self.match_compound_assignment()

            if compound is not None:
                self.emit(OpCode.OP_GET_UPVALUE, name.line)
                self.emit(upvalue, name.line)
                self.expression()
                self.emit(compound, name.line)
                self.emit(OpCode.OP_SET_UPVALUE, name.line)
                self.emit(upvalue, name.line)
            elif self.match(TokenType.EQUAL):
                self.expression()
                self.emit(OpCode.OP_SET_UPVALUE, name.line)
                self.emit(upvalue, name.line)
            else:
                self.emit(OpCode.OP_GET_UPVALUE, name.line)
                self.emit(upvalue, name.line)

            return

        compound = self.match_compound_assignment()

        if compound is not None:
            get_index = self.chunk.add_constant(identifier)
            if get_index >= MAX_CONSTANTS:
                raise SyntaxError(
                    f"[line {name.line}] Too many constants in one chunk."
                )

            self.emit(OpCode.OP_GET_GLOBAL, name.line)
            self.emit(get_index, name.line)

            self.expression()
            self.emit(compound, name.line)

            set_index = self.chunk.add_constant(identifier)
            if set_index >= MAX_CONSTANTS:
                raise SyntaxError(
                    f"[line {name.line}] Too many constants in one chunk."
                )

            self.emit(OpCode.OP_SET_GLOBAL, name.line)
            self.emit(set_index, name.line)
            return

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

    def call(self) -> None:
        argument_count = 0

        if not self.check(TokenType.RIGHT_PAREN):
            while True:
                self.expression()
                argument_count += 1

                if not self.match(TokenType.COMMA):
                    break

        self.consume(
            TokenType.RIGHT_PAREN,
            "Expected ')' after arguments.",
        )

        if argument_count > 255:
            raise SyntaxError(
                f"[line {self.previous().line}] "
                "Can't have more than 255 arguments."
            )

        self.emit(OpCode.OP_CALL, self.previous().line)
        self.emit(argument_count, self.previous().line)

    def dot(self) -> None:
        name_token = self.consume(TokenType.IDENTIFIER, "Expected property name after '.'.")
        line = name_token.line
        index = self.make_constant(name_token.raw_lexeme, line)

        compound = self.match_compound_assignment()

        if compound is not None:
            self.emit(OpCode.OP_DUP, line)
            self.emit(OpCode.OP_GET_PROPERTY, line)
            self.emit(index, line)
            self.expression()
            self.emit(compound, line)
            self.emit(OpCode.OP_SET_PROPERTY, line)
            self.emit(index, line)
        elif self.match(TokenType.EQUAL):
            self.expression()
            self.emit(OpCode.OP_SET_PROPERTY, line)
            self.emit(index, line)
        else:
            self.emit(OpCode.OP_GET_PROPERTY, line)
            self.emit(index, line)

    def this_expression(self) -> None:
        line = self.previous().line

        if self.current_class is None:
            raise SyntaxError(f"[line {line}] Can't use 'this' outside of a class.")

        self.named_variable("this", line)

    def super_expression(self) -> None:
        line = self.previous().line

        if self.current_class is None:
            raise SyntaxError(f"[line {line}] Can't use 'super' outside of a class.")

        if not self.current_class.has_superclass:
            raise SyntaxError(
                f"[line {line}] Can't use 'super' in a class with no superclass."
            )

        self.consume(TokenType.DOT, "Expected '.' after 'super'.")
        name_token = self.consume(TokenType.IDENTIFIER, "Expected superclass method name.")
        index = self.make_constant(name_token.raw_lexeme, name_token.line)

        self.named_variable("this", line)
        self.named_variable("super", line)

        self.emit(OpCode.OP_GET_SUPER, line)
        self.emit(index, line)

    def logical_and(self) -> None:
        line = self.previous().line

        end_jump = self.emit_jump(OpCode.OP_JUMP_IF_FALSE, line)

        self.emit(OpCode.OP_POP, line)
        self.parse_precedence(Precedence.AND)

        self.patch_jump(end_jump)

    def logical_or(self) -> None:
        line = self.previous().line

        else_jump = self.emit_jump(OpCode.OP_JUMP_IF_FALSE, line)
        end_jump = self.emit_jump(OpCode.OP_JUMP, line)

        self.patch_jump(else_jump)
        self.emit(OpCode.OP_POP, line)
        self.parse_precedence(Precedence.OR)

        self.patch_jump(end_jump)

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