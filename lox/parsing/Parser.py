from lox.parsing.Statement import *
from lox.scanning.Token import Token
from lox.parsing.Expression import *
from lox.scanning.TokenType import TokenType
from lox.scanning.constants import COMPOUND_ASSIGNMENT_OPERATORS

class Parser():
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0
        self.errors = []

    def parse(self) -> list[Statement]:
        statements = []
        while not self.last():
            statements.append(self.parse_statement())
        return statements

    def parse_statement(self) -> Statement:
        token = self.next()

        if token.token_type == TokenType.PRINT:
            return self.parse_print_statement()

        elif token.token_type == TokenType.LEFT_BRACE:
            return self.parse_block_statement()

        elif token.token_type == TokenType.WHILE:
            return self.parse_while_statement()
        
        elif token.token_type == TokenType.IF:
            return self.parse_if_statement()
        
        elif token.token_type == TokenType.FOR:
            return self.parse_for_statement()
        
        elif token.token_type == TokenType.VAR:
            return self.parse_var_declaration()
        
        elif token.token_type == TokenType.RETURN:
            return self.parse_return_statement()
        
        elif token.token_type == TokenType.FUN:
            return self.parse_fun_declaration()

        elif token.token_type == TokenType.CLASS:
            return self.parse_class_declaration()
        
        return self.parse_expression_statement()

    def parse_class_declaration(self) -> Statement:
        line = self.previous().line

        if self.next().token_type != TokenType.IDENTIFIER:
            raise SyntaxError(f"Expected class name, got `{self.previous()}` instead")
        name = self.previous().raw_lexeme

        superclass = None
        if self.next().token_type == TokenType.LESS:
            if self.next().token_type != TokenType.IDENTIFIER:
                raise SyntaxError(f"Expected superclass name, got `{self.previous()}` instead")
            superclass = Variable(self.previous().raw_lexeme, self.previous().line)
            self.next()

        if self.previous().token_type != TokenType.LEFT_BRACE:
            raise SyntaxError(f"Expected LEFT BRACE, got `{self.previous()}` instead")

        methods = []
        while not self.last() and self.peek().token_type != TokenType.RIGHT_BRACE:
            methods.append(self.parse_fun_declaration())

        if self.last():
            raise SyntaxError("Expected RIGHT BRACE, got end of file instead")

        if self.next().token_type != TokenType.RIGHT_BRACE:
            raise SyntaxError(f"Expected RIGHT BRACE, got `{self.previous()}` instead")

        return ClassDeclarationStatement(name, superclass, methods, line)

    # funDecl        → "fun" IDENTIFIER "(" parameters? ")" blockStmt ;
    def parse_fun_declaration(self) -> Statement:
        if self.next().token_type != TokenType.IDENTIFIER:
            raise SyntaxError(f"Expected IDENTIFIER, got `{self.previous()}` instead")
        name = self.previous().raw_lexeme

        if self.next().token_type != TokenType.LEFT_PAREN:
            raise SyntaxError(f"Expected LEFT PAREN, got `{self.previous()}` instead")

        parameters = []
        if self.next().token_type != TokenType.RIGHT_PAREN:
            parameters.append(self.parse_expression())
            while self.next().token_type == TokenType.COMMA:
                if self.previous().token_type == TokenType.RIGHT_PAREN:
                    self.position -= 1
                    break
                self.next()
                parameters.append(self.parse_expression())

        if self.previous().token_type != TokenType.RIGHT_PAREN:
            raise SyntaxError(f"Expected RIGHT PAREN, got `{self.previous()}` instead")

        self.next()

        body = self.parse_block_statement()
        return FunDeclarationStatement(name, parameters, body)

    # returnStmt     → "return" expression? ";" ;
    def parse_return_statement(self) -> Statement:
        line = self.previous().line

        if self.next().token_type == TokenType.SEMICOLON:
            return ReturnStatement(line=line)
        
        value = self.parse_expression()
        if self.next().token_type != TokenType.SEMICOLON:
            raise SyntaxError(f"Expected SEMICOLON, got `{self.previous()}` instead")

        return ReturnStatement(value, line)

    # forStmt        → "for" "(" ( varDecl | expressionStmt | ";") expression? ";" expression? ")" statement ;
    def parse_for_statement(self) -> Statement:
        token = self.next()
        if token.token_type != TokenType.LEFT_PAREN:
            raise SyntaxError(f"Expected LEFT PAREN, got `{token}` instead")

        token = self.next()

        initializer = None
        if token.token_type == TokenType.SEMICOLON:
            initializer = None
        elif token.token_type == TokenType.VAR:
            initializer = self.parse_var_declaration()
        else:
            initializer = self.parse_expression_statement()

        token = self.next()
        condition = None
        if token.token_type != TokenType.SEMICOLON:
            condition = self.parse_expression()
            if self.next().token_type != TokenType.SEMICOLON:
                raise SyntaxError(f"Expected SEMICOLON, got `{self.previous()}` instead")

        token = self.next()
        increment = None
        if token.token_type != TokenType.RIGHT_PAREN:
            increment = self.parse_expression()
            if self.next().token_type != TokenType.RIGHT_PAREN:
                raise SyntaxError(f"Expected RIGHT PAREN, got `{self.previous()}` instead")

        body = self.parse_statement()
        if increment:
            body = BlockStatement([body, ExpressionStatement(increment)])


        if condition is None:
            condition = Literal(True)

        body = WhileStatement(condition, body)

        if initializer:
            body = BlockStatement([initializer, body])

        return body

    # varDecl        → "var" IDENTIFIER ( "=" expression )? ";" ;
    def parse_var_declaration(self) -> Statement:
        token = self.next()
        if token.token_type != TokenType.IDENTIFIER:
            raise SyntaxError(f"Expected IDENTIFIER, got `{token}` instead")
        name = token.raw_lexeme

        initializer = None
        if self.next().token_type == TokenType.EQUAL:
            self.next()
            initializer = self.parse_expression()
        else:
            self.position -= 1

        if self.next().token_type != TokenType.SEMICOLON:
            raise SyntaxError(f"Expected `;`, got `{self.previous()}` instead")

        return VarDeclarationStatement(name, initializer)                                 

    # ifStmt        → "if" "(" expression ")" statement ( "else" statement )? ;
    def parse_if_statement(self) -> Statement:
        token = self.next()
        if token.token_type != TokenType.LEFT_PAREN:
            raise SyntaxError(f"Expected LEFT PAREN, got `{token}` instead")

        self.next()
        condition = self.parse_expression()
        if self.next().token_type != TokenType.RIGHT_PAREN:
            raise SyntaxError(f"Expected RIGHT PAREN, got `{self.previous()}` instead")

        then_branch = self.parse_statement()
        else_branch = None
        if not self.last():
            if self.next().token_type == TokenType.ELSE:
                else_branch = self.parse_statement()
            else:
                self.position -= 1

        return IfStatement(condition, then_branch, else_branch)

    # whileStmt     → "while" "(" expression ")" statement ;
    def parse_while_statement(self) -> Statement:
        token = self.next()
        if token.token_type != TokenType.LEFT_PAREN:
            raise SyntaxError(f"Expected LEFT PAREN, got `{token}` instead")
        
        self.next()
        condition = self.parse_expression()
        if self.next().token_type != TokenType.RIGHT_PAREN:
            raise SyntaxError(f"Expected RIGHT PAREN, got `{self.previous()}` instead")
        
        body = self.parse_statement()
        return WhileStatement(condition, body)

    # blockStmt       → "{" statement* "}" ;
    def parse_block_statement(self) -> Statement:
        statements = []

        while not self.last() and self.peek().token_type != TokenType.RIGHT_BRACE:
            statements.append(self.parse_statement()) 

        if self.last():
            raise SyntaxError("Expected RIGHT BRACE, got end of file instead")

        if self.next().token_type != TokenType.RIGHT_BRACE:
            raise SyntaxError(f"Expected RIGHT BRACE, got `{self.previous()}` instead")
        
        return BlockStatement(statements)

    # printStmt      → "print" expression ";" ;
    def parse_print_statement(self) -> PrintStatement:
        self.next()

        expr = self.parse_expression()
        if self.next().token_type != TokenType.SEMICOLON:
            raise SyntaxError(f"Expected `;`, got `{self.previous()}` instead")
        
        return PrintStatement(expr)

    def parse_expression_statement(self) -> Statement:
        expr = self.parse_assignment()
        token = self.next()

        if token.token_type != TokenType.SEMICOLON:
            raise SyntaxError(f"Expected `;`, got `{token}` instead")
        
        return ExpressionStatement(expr)

    def parse_expression(self) -> Expression:
        return self.parse_assignment()

    def parse_assignment(self) -> Expression:
        left = self.parse_logic_or()

        if not self.last():
            token = self.next()
            if token.token_type == TokenType.EQUAL:
                if isinstance(left, Get):
                    self.next()
                    right = self.parse_assignment()
                    return Set(left.target, left.name, right, token.line)
                if not isinstance(left, Variable):
                    raise SyntaxError(f"Invalid assignment target: `{left}`")
                self.next()
                right = self.parse_assignment()
                return Assignment(left.name, right, token.line)
            elif token.token_type in COMPOUND_ASSIGNMENT_OPERATORS:
                operator = COMPOUND_ASSIGNMENT_OPERATORS[token.token_type]

                if isinstance(left, Get):
                    self.next()
                    right = self.parse_assignment()
                    return CompoundSet(left.target, left.name, operator, right, token.line)

                if not isinstance(left, Variable):
                    raise SyntaxError(f"Invalid assignment target: `{left}`")
                self.next()
                right = self.parse_assignment()
                return Assignment(left.name, Binary(left, operator, right, token.line), token.line)
            else:
                self.position -= 1

        return left

    # logic_or      → logic_and ( "or" logic_and )* ;
    def parse_logic_or(self) -> Expression:
        left = self.parse_logic_and()

        while not self.last():
            token = self.next()
            if token.token_type == TokenType.OR:
                self.next()
                right = self.parse_logic_and()
                left = Logic(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # logic_and     → equality ( "and" equality )* ;
    def parse_logic_and(self) -> Expression:
        left = self.parse_equality()

        while not self.last():
            token = self.next()
            if token.token_type == TokenType.AND:
                self.next()
                right = self.parse_equality()
                left = Logic(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # equality       → comparison ( ( "!=" | "==" ) comparison )* ;
    def parse_equality(self) -> Expression:
        left = self.parse_comparison()

        while not self.last():
            token = self.next()
            if token.token_type in (TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL):
                self.next()
                right = self.parse_comparison()
                left = Binary(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # comparison     → term ( ( ">" | ">=" | "<" | "<=" ) term )* ;
    def parse_comparison(self) -> Expression:
        left = self.parse_term()

        while not self.last():
            token = self.next()
            if token.token_type in (TokenType.GREATER, TokenType.GREATER_EQUAL, TokenType.LESS, TokenType.LESS_EQUAL):
                self.next()
                right = self.parse_term()
                left = Binary(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # term           → factor ( ( "-" | "+" ) factor )* ;
    def parse_term(self) -> Expression:
        left = self.parse_factor()

        while not self.last():
            token = self.next()
            if token.token_type in (TokenType.MINUS, TokenType.PLUS):
                self.next()
                right = self.parse_factor()
                left = Binary(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # factor         → unary ( ( "/" | "*" | "%" ) unary )* ;
    def parse_factor(self) -> Expression:
        left = self.parse_unary()

        while not self.last():
            token = self.next()
            if token.token_type in (TokenType.SLASH, TokenType.STAR, TokenType.PERCENT):
                self.next()
                right = self.parse_unary()
                left = Binary(left, token.token_type, right, token.line)
            else:
                self.position -= 1
                break

        return left

    # unary          → ( "!" | "-" ) unary ary | call  ;
    def parse_unary(self) -> Expression:
        token = self.previous()

        if token.token_type == TokenType.MINUS or token.token_type == TokenType.BANG:
            self.next()
            if self.last():
                raise SyntaxError(f"Expected expression after `{token.token_type}`, got nothing")
            right = self.parse_unary()
            return Unary(token.token_type, right, token.line)
        
        return self.parse_call()

    # call           → primary ( "(" arguments? ")" )* ;
    # arguments      → expression ( "," expression )* ;
    def parse_call(self) -> Expression:
        callee = self.parse_primary()

        if not callee:
            raise SyntaxError("Expected primary expression for function call")

        while not self.last():
            token = self.next()
            if token.token_type == TokenType.LEFT_PAREN:
                callee = Call(callee, self.parse_arguments(), token.line)
            elif token.token_type == TokenType.DOT:
                if self.next().token_type != TokenType.IDENTIFIER:
                    raise SyntaxError(f"Expected property name after `.`, got `{self.previous()}` instead")
                callee = Get(callee, self.previous().raw_lexeme, token.line)
            else:
                self.position -= 1
                break

        return callee

    def parse_arguments(self) -> list[Expression]:
        self.next()

        # `f()` is a valid call: there is nothing between the parentheses
        if self.previous().token_type == TokenType.RIGHT_PAREN:
            return []

        args = []
        while not self.last():
            expr = self.parse_expression()
            if not expr:
                raise SyntaxError("Expected expression for function argument")
            args.append(expr)
            if self.next().token_type != TokenType.COMMA:
                break
            else:
                self.next()

        if self.previous().token_type != TokenType.RIGHT_PAREN:
            raise SyntaxError("Expected ')' after function arguments")

        return args

    # primary        → NUMBER | STRING | "true" | "false" | "nil" | "(" expression ")" | IDENTIFIER ;
    def parse_primary(self) -> Expression:
        token = self.previous()

        if token.token_type == TokenType.FALSE:
            return Literal(False)
        
        elif token.token_type == TokenType.TRUE:
            return Literal(True)

        elif token.token_type == TokenType.NUMBER:
            return Literal(token.literal)

        elif token.token_type == TokenType.STRING:
            return Literal(token.literal)
        
        elif token.token_type == TokenType.NIL:
            return Literal(None)
        
        elif token.token_type == TokenType.IDENTIFIER:
            return Variable(token.raw_lexeme, token.line)

        elif token.token_type == TokenType.THIS:
            return This(token.line)

        elif token.token_type == TokenType.SUPER:
            if self.next().token_type != TokenType.DOT:
                raise SyntaxError(f"Expected `.` after `super`, got `{self.previous()}` instead")
            if self.next().token_type != TokenType.IDENTIFIER:
                raise SyntaxError(f"Expected superclass method name, got `{self.previous()}` instead")
            return Super(self.previous().raw_lexeme, token.line)

        elif token.token_type == TokenType.LEFT_PAREN:
            self.next()
            expr = self.parse_expression()
            if not expr:
                raise SyntaxError("Expected expression after '(', got nothing")
            if self.next().token_type != TokenType.RIGHT_PAREN:
                raise SyntaxError(f"Expected ')', got `{self.previous()}` instead")
            return Grouping(expr)

        raise SyntaxError(f"Expected expression, got `{self.previous()}` instead")

    def next(self):
        if not self.last():
            self.position += 1
        return self.previous()

    def peek(self):
        if not self.last():
            return self.tokens[self.position]
        return None

    def last(self):
        return self.tokens[self.position].token_type == TokenType.EOF

    def previous(self):
        return self.tokens[self.position - 1] if self.position > 0 else None

