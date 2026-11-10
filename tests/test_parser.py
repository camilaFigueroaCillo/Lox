import pytest

from lox.parsing.Parser import Parser
from lox.scanning.Scanner import Scanner
from lox.scanning.Token import Token
from lox.scanning.TokenType import TokenType

from lox.parsing.Expression import (
    Literal,
    Variable,
    Binary,
    Unary,
    Grouping,
    Logic,
    Assignment,
    Call,
    Get,
    Set,
    This,
    Super,
)

from lox.parsing.Statement import (
    ClassDeclarationStatement,
    PrintStatement,
    ExpressionStatement,
    BlockStatement,
    WhileStatement,
    IfStatement,
    VarDeclarationStatement,
    ReturnStatement,
    FunDeclarationStatement,
)


def token(token_type, literal=None, raw_lexeme=None):
    if raw_lexeme is None:
        raw_lexeme = literal

    return Token(token_type, raw_lexeme, 1, literal)


def parse(*tokens):
    tokens = list(tokens)

    if not tokens or tokens[-1].token_type != TokenType.EOF:
        tokens.append(token(TokenType.EOF))

    return Parser(tokens).parse()

def test_parse_number():
    statements = parse(
        token(TokenType.NUMBER, 123, "123"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, ExpressionStatement)
    assert isinstance(stmt.expression, Literal)
    assert stmt.expression.value == 123


def test_parse_string():
    statements = parse(
        token(TokenType.STRING, "hello", '"hello"'),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Literal)
    assert expr.value == "hello"


def test_parse_true():
    statements = parse(
        token(TokenType.TRUE, "true"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Literal)
    assert expr.value is True


def test_parse_false():
    statements = parse(
        token(TokenType.FALSE, "false"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Literal)
    assert expr.value is False


def test_parse_nil():
    statements = parse(
        token(TokenType.NIL, "nil"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Literal)
    assert expr.value is None


def test_parse_identifier():
    statements = parse(
        token(TokenType.IDENTIFIER, "foo", "foo"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Variable)
    assert expr.name == "foo"

def test_parse_addition():
    statements = parse(
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.PLUS, "+"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.PLUS
    assert isinstance(expr.left, Literal)
    assert isinstance(expr.right, Literal)


def test_parse_subtraction():
    statements = parse(
        token(TokenType.NUMBER, 5, "5"),
        token(TokenType.MINUS, "-"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.MINUS


def test_subtraction_is_left_associative():
    statements = parse(
        token(TokenType.NUMBER, 5, "5"),
        token(TokenType.MINUS, "-"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.MINUS, "-"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    # (5 - 3) - 1, not 5 - (3 - 1)
    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.MINUS
    assert isinstance(expr.right, Literal)
    assert expr.right.value == 1

    assert isinstance(expr.left, Binary)
    assert expr.left.operator == TokenType.MINUS
    assert expr.left.left.value == 5
    assert expr.left.right.value == 3


def test_division_is_left_associative():
    statements = parse(
        token(TokenType.NUMBER, 8, "8"),
        token(TokenType.SLASH, "/"),
        token(TokenType.NUMBER, 4, "4"),
        token(TokenType.SLASH, "/"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    # (8 / 4) / 2, not 8 / (4 / 2)
    assert isinstance(expr, Binary)
    assert expr.right.value == 2
    assert isinstance(expr.left, Binary)
    assert expr.left.left.value == 8
    assert expr.left.right.value == 4


def test_parse_multiplication():
    statements = parse(
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.STAR, "*"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.STAR


def test_parse_division():
    statements = parse(
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.SLASH, "/"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.SLASH


def test_parse_modulo():
    statements = parse(
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.PERCENT, "%"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.PERCENT


def test_multiplication_has_precedence_over_addition():
    statements = parse(
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.PLUS, "+"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.STAR, "*"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.PLUS

    assert isinstance(expr.left, Literal)

    assert isinstance(expr.right, Binary)
    assert expr.right.operator == TokenType.STAR


def test_grouping_changes_precedence():
    statements = parse(
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.PLUS, "+"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.RIGHT_PAREN, ")"),
        token(TokenType.STAR, "*"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == TokenType.STAR
    assert isinstance(expr.left, Grouping)


def test_parse_unary_minus():
    statements = parse(
        token(TokenType.MINUS, "-"),
        token(TokenType.NUMBER, 5, "5"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Unary)
    assert expr.operator == TokenType.MINUS
    assert isinstance(expr.right, Literal)


def test_parse_unary_bang():
    statements = parse(
        token(TokenType.BANG, "!"),
        token(TokenType.TRUE, "true"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Unary)
    assert expr.operator == TokenType.BANG


@pytest.mark.parametrize(
    "operator",
    [
        TokenType.GREATER,
        TokenType.GREATER_EQUAL,
        TokenType.LESS,
        TokenType.LESS_EQUAL,
    ],
)
def test_parse_comparison(operator):
    statements = parse(
        token(TokenType.NUMBER, 1, "1"),
        token(operator, str(operator)),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == operator


@pytest.mark.parametrize(
    "operator",
    [
        TokenType.EQUAL_EQUAL,
        TokenType.BANG_EQUAL,
    ],
)
def test_parse_equality(operator):
    statements = parse(
        token(TokenType.NUMBER, 1, "1"),
        token(operator, str(operator)),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Binary)
    assert expr.operator == operator

def test_parse_logical_and():
    statements = parse(
        token(TokenType.TRUE, "true"),
        token(TokenType.AND, "and"),
        token(TokenType.FALSE, "false"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Logic)
    assert expr.operator == TokenType.AND


def test_parse_logical_or():
    statements = parse(
        token(TokenType.TRUE, "true"),
        token(TokenType.OR, "or"),
        token(TokenType.FALSE, "false"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Logic)
    assert expr.operator == TokenType.OR


def test_parse_assignment():
    statements = parse(
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.EQUAL, "="),
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Assignment)
    assert expr.name == "x"
    assert isinstance(expr.value, Literal)


def test_assignment_to_literal_is_invalid():
    with pytest.raises(SyntaxError, match="Invalid assignment target"):
        parse(
            token(TokenType.NUMBER, 10, "10"),
            token(TokenType.EQUAL, "="),
            token(TokenType.NUMBER, 20, "20"),
            token(TokenType.SEMICOLON, ";"),
        )


def test_parse_print():
    statements = parse(
        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 42, "42"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, PrintStatement)
    assert isinstance(stmt.expression, Literal)


def test_parse_var_declaration():
    statements = parse(
        token(TokenType.VAR, "var"),
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, VarDeclarationStatement)
    assert stmt.name == "x"
    assert stmt.initializer is None


def test_parse_var_declaration_with_initializer():
    statements = parse(
        token(TokenType.VAR, "var"),
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.EQUAL, "="),
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, VarDeclarationStatement)
    assert stmt.name == "x"
    assert isinstance(stmt.initializer, Literal)


def test_var_without_identifier_is_invalid():
    with pytest.raises(SyntaxError, match="Expected IDENTIFIER"):
        parse(
            token(TokenType.VAR, "var"),
            token(TokenType.NUMBER, 10, "10"),
            token(TokenType.SEMICOLON, ";"),
        )


def test_var_without_semicolon_is_invalid():
    with pytest.raises(SyntaxError, match="Expected `;`"):
        parse(
            token(TokenType.VAR, "var"),
            token(TokenType.IDENTIFIER, "x", "x"),
        )


def test_parse_empty_block():
    statements = parse(
        token(TokenType.LEFT_BRACE, "{"),
        token(TokenType.RIGHT_BRACE, "}"),
    )

    stmt = statements[0]

    assert isinstance(stmt, BlockStatement)
    assert stmt.statements == []


def test_parse_block():
    statements = parse(
        token(TokenType.LEFT_BRACE, "{"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.RIGHT_BRACE, "}"),
    )

    stmt = statements[0]

    assert isinstance(stmt, BlockStatement)
    assert len(stmt.statements) == 2
    assert isinstance(stmt.statements[0], PrintStatement)
    assert isinstance(stmt.statements[1], PrintStatement)


def test_parse_if():
    statements = parse(
        token(TokenType.IF, "if"),
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.TRUE, "true"),
        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, IfStatement)
    assert isinstance(stmt.condition, Literal)
    assert isinstance(stmt.then_branch, PrintStatement)
    assert stmt.else_branch is None


def test_parse_if_else():
    statements = parse(
        token(TokenType.IF, "if"),
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.TRUE, "true"),
        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.ELSE, "else"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, IfStatement)
    assert isinstance(stmt.then_branch, PrintStatement)
    assert isinstance(stmt.else_branch, PrintStatement)


def test_if_without_parenthesis_is_invalid():
    with pytest.raises(SyntaxError, match="Expected LEFT PAREN"):
        parse(
            token(TokenType.IF, "if"),
            token(TokenType.TRUE, "true"),
        )


def test_parse_while():
    statements = parse(
        token(TokenType.WHILE, "while"),
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.TRUE, "true"),
        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, WhileStatement)
    assert isinstance(stmt.condition, Literal)
    assert isinstance(stmt.body, PrintStatement)


def test_parse_for_without_initializer():
    statements = parse(
        token(TokenType.FOR, "for"),
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.TRUE, "true"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, WhileStatement)


def test_parse_for_with_initializer():
    statements = parse(
        token(TokenType.FOR, "for"),
        token(TokenType.LEFT_PAREN, "("),

        token(TokenType.VAR, "var"),
        token(TokenType.IDENTIFIER, "i", "i"),
        token(TokenType.EQUAL, "="),
        token(TokenType.NUMBER, 0, "0"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.TRUE, "true"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.IDENTIFIER, "i", "i"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, BlockStatement)
    assert len(stmt.statements) == 2

    assert isinstance(stmt.statements[0], VarDeclarationStatement)
    assert isinstance(stmt.statements[1], WhileStatement)


def test_parse_for_with_increment():
    statements = parse(
        token(TokenType.FOR, "for"),
        token(TokenType.LEFT_PAREN, "("),

        token(TokenType.SEMICOLON, ";"),

        token(TokenType.TRUE, "true"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.IDENTIFIER, "i", "i"),
        token(TokenType.EQUAL, "="),
        token(TokenType.IDENTIFIER, "i", "i"),
        token(TokenType.PLUS, "+"),
        token(TokenType.NUMBER, 1, "1"),

        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.PRINT, "print"),
        token(TokenType.IDENTIFIER, "i", "i"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, WhileStatement)
    assert isinstance(stmt.body, BlockStatement)

    assert len(stmt.body.statements) == 2
    assert isinstance(stmt.body.statements[0], PrintStatement)
    assert isinstance(stmt.body.statements[1], ExpressionStatement)


def test_parse_return_without_value():
    statements = parse(
        token(TokenType.RETURN, "return"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, ReturnStatement)


def test_parse_return_with_value():
    statements = parse(
        token(TokenType.RETURN, "return"),
        token(TokenType.NUMBER, 42, "42"),
        token(TokenType.SEMICOLON, ";"),
    )

    stmt = statements[0]

    assert isinstance(stmt, ReturnStatement)
    assert isinstance(stmt.value, Literal)


def test_parse_function_call():
    statements = parse(
        token(TokenType.IDENTIFIER, "foo", "foo"),
        token(TokenType.LEFT_PAREN, "("),

        token(TokenType.NUMBER, 1, "1"),
        token(TokenType.COMMA, ","),

        token(TokenType.NUMBER, 2, "2"),

        token(TokenType.RIGHT_PAREN, ")"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Call)
    assert len(expr.arguments) == 2


def test_parse_function_call_without_arguments():
    statements = parse(
        token(TokenType.IDENTIFIER, "foo", "foo"),
        token(TokenType.LEFT_PAREN, "("),
        token(TokenType.RIGHT_PAREN, ")"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Call)
    assert expr.arguments == []


def test_parse_function_declaration():
    statements = parse(
        token(TokenType.FUN, "fun"),
        token(TokenType.IDENTIFIER, "foo", "foo"),
        token(TokenType.LEFT_PAREN, "("),

        token(TokenType.IDENTIFIER, "a", "a"),
        token(TokenType.COMMA, ","),
        token(TokenType.IDENTIFIER, "b", "b"),

        token(TokenType.RIGHT_PAREN, ")"),

        token(TokenType.LEFT_BRACE, "{"),
        token(TokenType.PRINT, "print"),
        token(TokenType.IDENTIFIER, "a", "a"),
        token(TokenType.SEMICOLON, ";"),
        token(TokenType.RIGHT_BRACE, "}"),
    )

    stmt = statements[0]

    assert isinstance(stmt, FunDeclarationStatement)
    assert stmt.name == "foo"
    assert len(stmt.parameters) == 2
    assert isinstance(stmt.body, BlockStatement)


def test_expression_requires_semicolon():
    with pytest.raises(SyntaxError, match="Expected `;`"):
        parse(
            token(TokenType.NUMBER, 10, "10"),
        )


def test_print_requires_semicolon():
    with pytest.raises(SyntaxError, match="Expected `;`"):
        parse(
            token(TokenType.PRINT, "print"),
            token(TokenType.NUMBER, 10, "10"),
        )


def test_while_requires_right_parenthesis():
    with pytest.raises(SyntaxError, match="Expected RIGHT PAREN"):
        parse(
            token(TokenType.WHILE, "while"),
            token(TokenType.LEFT_PAREN, "("),
            token(TokenType.TRUE, "true"),
        )


def test_block_requires_right_brace():
    with pytest.raises(SyntaxError, match="Expected RIGHT BRACE"):
        parse(
            token(TokenType.LEFT_BRACE, "{"),
            token(TokenType.PRINT, "print"),
            token(TokenType.NUMBER, 1, "1"),
            token(TokenType.SEMICOLON, ";"),
        )


def test_unary_requires_expression():
    with pytest.raises(SyntaxError):
        parse(
            token(TokenType.MINUS, "-"),
            token(TokenType.SEMICOLON, ";"),
        )


def test_grouping_requires_right_parenthesis():
    with pytest.raises(SyntaxError):
        parse(
            token(TokenType.LEFT_PAREN, "("),
            token(TokenType.NUMBER, 1, "1"),
            token(TokenType.SEMICOLON, ";"),
        )


def test_parse_multiple_statements():
    statements = parse(
        token(TokenType.VAR, "var"),
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.EQUAL, "="),
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.SEMICOLON, ";"),

        token(TokenType.PRINT, "print"),
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.SEMICOLON, ";"),
    )

    assert len(statements) == 2

    assert isinstance(statements[0], VarDeclarationStatement)
    assert isinstance(statements[1], PrintStatement)


@pytest.mark.parametrize(
    "compound, operator",
    [
        (TokenType.PLUS_EQUAL, TokenType.PLUS),
        (TokenType.MINUS_EQUAL, TokenType.MINUS),
        (TokenType.STAR_EQUAL, TokenType.STAR),
        (TokenType.SLASH_EQUAL, TokenType.SLASH),
        (TokenType.PERCENT_EQUAL, TokenType.PERCENT),
    ],
)
def test_compound_assignment_desugars_into_a_binary(compound, operator):
    statements = parse(
        token(TokenType.IDENTIFIER, "x", "x"),
        token(compound, "op"),
        token(TokenType.NUMBER, 10, "10"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr, Assignment)
    assert expr.name == "x"
    assert isinstance(expr.value, Binary)
    assert expr.value.operator == operator
    assert isinstance(expr.value.left, Variable)
    assert expr.value.left.name == "x"
    assert isinstance(expr.value.right, Literal)


def test_compound_assignment_takes_the_whole_right_side():
    statements = parse(
        token(TokenType.IDENTIFIER, "x", "x"),
        token(TokenType.PLUS_EQUAL, "+="),
        token(TokenType.NUMBER, 2, "2"),
        token(TokenType.STAR, "*"),
        token(TokenType.NUMBER, 3, "3"),
        token(TokenType.SEMICOLON, ";"),
    )

    expr = statements[0].expression

    assert isinstance(expr.value.right, Binary)
    assert expr.value.right.operator == TokenType.STAR


def test_compound_assignment_to_literal_is_invalid():
    with pytest.raises(SyntaxError):
        parse(
            token(TokenType.NUMBER, 1, "1"),
            token(TokenType.PLUS_EQUAL, "+="),
            token(TokenType.NUMBER, 2, "2"),
            token(TokenType.SEMICOLON, ";"),
        )


def parse_source(source: str):
    return Parser(Scanner(source).scan()).parse()


class TestClasses:
    def test_parse_an_empty_class(self):
        statement = parse_source("class Empty {}")[0]

        assert isinstance(statement, ClassDeclarationStatement)
        assert statement.name == "Empty"
        assert statement.superclass is None
        assert statement.methods == []

    def test_parse_methods(self):
        statement = parse_source("class A { one() { return 1; } two(x) { return x; } }")[0]

        assert [method.name for method in statement.methods] == ["one", "two"]
        assert len(statement.methods[1].parameters) == 1

    def test_parse_a_superclass(self):
        statement = parse_source("class Dog < Animal {}")[0]

        assert isinstance(statement.superclass, Variable)
        assert statement.superclass.name == "Animal"

    def test_parse_a_property_access(self):
        expression = parse_source("a.b;")[0].expression

        assert isinstance(expression, Get)
        assert expression.name == "b"
        assert isinstance(expression.target, Variable)

    def test_property_accesses_chain_to_the_left(self):
        expression = parse_source("a.b.c;")[0].expression

        assert isinstance(expression, Get)
        assert expression.name == "c"
        assert isinstance(expression.target, Get)
        assert expression.target.name == "b"

    def test_parse_a_property_assignment(self):
        expression = parse_source("a.b = 1;")[0].expression

        assert isinstance(expression, Set)
        assert expression.name == "b"
        assert isinstance(expression.value, Literal)

    def test_a_call_can_be_a_property_target(self):
        expression = parse_source("a.b().c = 1;")[0].expression

        assert isinstance(expression, Set)
        assert isinstance(expression.target, Call)

    def test_parse_this(self):
        statement = parse_source("class A { m() { return this.x; } }")[0]
        returned = statement.methods[0].body.statements[0].value

        assert isinstance(returned, Get)
        assert isinstance(returned.target, This)

    def test_parse_super(self):
        statement = parse_source("class B < A { m() { return super.m(); } }")[0]
        returned = statement.methods[0].body.statements[0].value

        assert isinstance(returned, Call)
        assert isinstance(returned.callee, Super)
        assert returned.callee.method == "m"

    @pytest.mark.parametrize(
        "source",
        [
            "class {}",
            "class A",
            "class A {",
            "class A { m() { return 1; }",
            "class A { 1 }",
            "class A < {}",
            "class A { m() { return super; } }",
            "class A { m() { return super.; } }",
            "print a.;",
        ],
    )
    def test_invalid_class_syntax(self, source):
        with pytest.raises(SyntaxError):
            parse_source(source)


class TestUnterminatedBlocks:
    @pytest.mark.parametrize(
        "source",
        [
            "{ { }",
            "{ var a = 1;",
            "fun f() { { }",
            "if (true) { { }",
            "while (false) { { }",
            "class A { m() { return 1; }",
        ],
    )
    def test_an_unterminated_block_is_a_syntax_error(self, source):
        with pytest.raises(SyntaxError):
            parse_source(source)
