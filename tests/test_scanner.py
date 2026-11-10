import pytest

from lox.scanning.Scanner import Scanner
from lox.scanning.Token import Token
from lox.scanning.TokenType import TokenType


def scan(source: str) -> Scanner:
    scanner = Scanner(source)
    scanner.scan()
    return scanner


def token_types(scanner: Scanner) -> list:
    return [token.token_type for token in scanner.tokens]


def test_empty_source_produces_only_eof():
    scanner = scan("")

    assert scanner.tokens == [Token(TokenType.EOF, "", 1)]
    assert scanner.errors == []


class TestSingleCharTokens:
    @pytest.mark.parametrize(
        "lexeme, expected_type",
        [
            ("(", TokenType.LEFT_PAREN),
            (")", TokenType.RIGHT_PAREN),
            ("{", TokenType.LEFT_BRACE),
            ("}", TokenType.RIGHT_BRACE),
            (",", TokenType.COMMA),
            (".", TokenType.DOT),
            ("-", TokenType.MINUS),
            ("+", TokenType.PLUS),
            (";", TokenType.SEMICOLON),
            ("*", TokenType.STAR),
            ("%", TokenType.PERCENT),
        ],
    )
    def test_single_char_token(self, lexeme, expected_type):
        scanner = scan(lexeme)

        assert scanner.tokens == [
            Token(expected_type, lexeme, 1),
            Token(TokenType.EOF, "", 1),
        ]

    def test_slash_alone_is_a_token(self):
        scanner = scan("/")

        assert scanner.tokens == [
            Token(TokenType.SLASH, "/", 1),
            Token(TokenType.EOF, "", 1),
        ]


class TestTwoCharTokens:
    @pytest.mark.parametrize(
        "lexeme, short_type, long_type",
        [
            ("!", TokenType.BANG, TokenType.BANG_EQUAL),
            ("=", TokenType.EQUAL, TokenType.EQUAL_EQUAL),
            ("<", TokenType.LESS, TokenType.LESS_EQUAL),
            (">", TokenType.GREATER, TokenType.GREATER_EQUAL),
        ],
    )
    def test_short_form(self, lexeme, short_type, long_type):
        scanner = scan(lexeme)

        assert token_types(scanner) == [short_type, TokenType.EOF]

    @pytest.mark.parametrize(
        "lexeme, short_type, long_type",
        [
            ("!=", TokenType.BANG, TokenType.BANG_EQUAL),
            ("==", TokenType.EQUAL, TokenType.EQUAL_EQUAL),
            ("<=", TokenType.LESS, TokenType.LESS_EQUAL),
            (">=", TokenType.GREATER, TokenType.GREATER_EQUAL),
        ],
    )
    def test_long_form(self, lexeme, short_type, long_type):
        scanner = scan(lexeme)

        assert scanner.tokens == [
            Token(long_type, lexeme, 1),
            Token(TokenType.EOF, "", 1),
        ]


class TestCommentsAndWhitespace:
    def test_line_comment_is_ignored(self):
        scanner = scan("// this whole line is a comment")

        assert token_types(scanner) == [TokenType.EOF]

    def test_line_comment_stops_at_newline(self):
        scanner = scan("// comment\n+")

        assert scanner.tokens == [
            Token(TokenType.PLUS, "+", 2),
            Token(TokenType.EOF, "", 2),
        ]

    @pytest.mark.parametrize("whitespace", [" ", "\t", "\r", "   \t\r  "])
    def test_whitespace_is_ignored(self, whitespace):
        scanner = scan(whitespace)

        assert token_types(scanner) == [TokenType.EOF]

    def test_newline_increments_line_and_is_not_a_token(self):
        scanner = scan("+\n\n-")

        assert scanner.tokens == [
            Token(TokenType.PLUS, "+", 1),
            Token(TokenType.MINUS, "-", 3),
            Token(TokenType.EOF, "", 3),
        ]


class TestStrings:
    def test_simple_string(self):
        scanner = scan('"hola mundo"')

        assert scanner.tokens == [
            Token(TokenType.STRING, '"hola mundo"', 1, literal="hola mundo"),
            Token(TokenType.EOF, "", 1),
        ]
        assert scanner.errors == []

    def test_empty_string(self):
        scanner = scan('""')

        assert scanner.tokens == [
            Token(TokenType.STRING, '""', 1, literal=""),
            Token(TokenType.EOF, "", 1),
        ]

    def test_string_spanning_multiple_lines(self):
        scanner = scan('"line1\nline2"')

        assert scanner.tokens[0] == Token(
            TokenType.STRING, '"line1\nline2"', 2, literal="line1\nline2"
        )
        assert scanner.tokens[-1].line == 2

    def test_unterminated_string_reports_error_and_no_token(self):
        scanner = scan('"never closed')

        assert token_types(scanner) == [TokenType.EOF]
        assert len(scanner.errors) == 1
        line, message = scanner.errors[0]
        assert line == 1
        assert "never closed" in message


class TestNumbers:
    def test_integer_literal(self):
        scanner = scan("123")

        assert scanner.tokens == [
            Token(TokenType.NUMBER, "123", 1, literal=123.0),
            Token(TokenType.EOF, "", 1),
        ]

    def test_float_literal(self):
        scanner = scan("1.5")

        assert scanner.tokens == [
            Token(TokenType.NUMBER, "1.5", 1, literal=1.5),
            Token(TokenType.EOF, "", 1),
        ]

    def test_trailing_dot_is_not_part_of_the_number(self):
        scanner = scan("123.")

        assert scanner.tokens == [
            Token(TokenType.NUMBER, "123", 1, literal=123.0),
            Token(TokenType.DOT, ".", 1),
            Token(TokenType.EOF, "", 1),
        ]

    def test_second_dot_is_not_part_of_the_number(self):
        scanner = scan("1.2.3")

        assert scanner.tokens == [
            Token(TokenType.NUMBER, "1.2", 1, literal=1.2),
            Token(TokenType.DOT, ".", 1),
            Token(TokenType.NUMBER, "3", 1, literal=3.0),
            Token(TokenType.EOF, "", 1),
        ]
        assert scanner.errors == []


class TestIdentifiersAndKeywords:
    @pytest.mark.parametrize(
        "identifier", ["foo", "_foo", "foo_bar", "camelCase", "snake_case_2", "a1"]
    )
    def test_plain_identifier(self, identifier):
        scanner = scan(identifier)

        assert scanner.tokens == [
            Token(TokenType.IDENTIFIER, identifier, 1),
            Token(TokenType.EOF, "", 1),
        ]

    @pytest.mark.parametrize(
        "keyword, expected_type",
        [
            ("and", TokenType.AND),
            ("class", TokenType.CLASS),
            ("else", TokenType.ELSE),
            ("false", TokenType.FALSE),
            ("fun", TokenType.FUN),
            ("for", TokenType.FOR),
            ("if", TokenType.IF),
            ("nil", TokenType.NIL),
            ("or", TokenType.OR),
            ("print", TokenType.PRINT),
            ("return", TokenType.RETURN),
            ("super", TokenType.SUPER),
            ("this", TokenType.THIS),
            ("true", TokenType.TRUE),
            ("var", TokenType.VAR),
            ("while", TokenType.WHILE),
        ],
    )
    def test_keyword(self, keyword, expected_type):
        scanner = scan(keyword)

        assert scanner.tokens == [
            Token(expected_type, keyword, 1),
            Token(TokenType.EOF, "", 1),
        ]

    def test_identifier_with_keyword_prefix_is_not_a_keyword(self):
        scanner = scan("classroom")

        assert scanner.tokens == [
            Token(TokenType.IDENTIFIER, "classroom", 1),
            Token(TokenType.EOF, "", 1),
        ]


class TestErrors:
    def test_unexpected_character_reports_error_and_no_token(self):
        scanner = scan("@")

        assert token_types(scanner) == [TokenType.EOF]
        assert len(scanner.errors) == 1
        line, message = scanner.errors[0]
        assert line == 1
        assert "@" in message

    def test_scanning_continues_after_an_error(self):
        scanner = scan("@+")

        assert scanner.tokens == [
            Token(TokenType.PLUS, "+", 1),
            Token(TokenType.EOF, "", 1),
        ]
        assert len(scanner.errors) == 1

    def test_multiple_errors_are_all_collected(self):
        scanner = scan("@#$")

        assert token_types(scanner) == [TokenType.EOF]
        assert len(scanner.errors) == 3


class TestIntegration:
    def test_full_statement(self):
        source = 'var x = "hola" + 1.5; // esto es un comentario'
        scanner = scan(source)

        assert scanner.tokens == [
            Token(TokenType.VAR, "var", 1),
            Token(TokenType.IDENTIFIER, "x", 1),
            Token(TokenType.EQUAL, "=", 1),
            Token(TokenType.STRING, '"hola"', 1, literal="hola"),
            Token(TokenType.PLUS, "+", 1),
            Token(TokenType.NUMBER, "1.5", 1, literal=1.5),
            Token(TokenType.SEMICOLON, ";", 1),
            Token(TokenType.EOF, "", 1),
        ]
        assert scanner.errors == []

    def test_multiline_source_tracks_line_numbers(self):
        source = "var a = 1;\nvar b = 2;\nprint a + b;"
        scanner = scan(source)

        lines = [token.line for token in scanner.tokens]
        assert lines == [1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3]


class TestCompoundAssignmentOperators:
    @pytest.mark.parametrize(
        "lexeme, expected_type",
        [
            ("+=", TokenType.PLUS_EQUAL),
            ("-=", TokenType.MINUS_EQUAL),
            ("*=", TokenType.STAR_EQUAL),
            ("/=", TokenType.SLASH_EQUAL),
            ("%=", TokenType.PERCENT_EQUAL),
        ],
    )
    def test_compound_operator(self, lexeme, expected_type):
        scanner = scan(lexeme)

        assert scanner.tokens == [
            Token(expected_type, lexeme, 1),
            Token(TokenType.EOF, "", 1),
        ]
        assert scanner.errors == []

    @pytest.mark.parametrize(
        "lexeme, expected_type",
        [
            ("+", TokenType.PLUS),
            ("-", TokenType.MINUS),
            ("*", TokenType.STAR),
            ("/", TokenType.SLASH),
            ("%", TokenType.PERCENT),
        ],
    )
    def test_the_operator_alone_is_still_a_single_token(self, lexeme, expected_type):
        scanner = scan(lexeme)

        assert token_types(scanner) == [expected_type, TokenType.EOF]

    def test_a_space_separates_the_operator_from_the_equal(self):
        scanner = scan("+ =")

        assert token_types(scanner) == [
            TokenType.PLUS,
            TokenType.EQUAL,
            TokenType.EOF,
        ]

    def test_a_comment_is_not_a_slash_equal(self):
        scanner = scan("// x /= 1")

        assert token_types(scanner) == [TokenType.EOF]

    def test_compound_assignment_statement(self):
        scanner = scan("x += 1;")

        assert token_types(scanner) == [
            TokenType.IDENTIFIER,
            TokenType.PLUS_EQUAL,
            TokenType.NUMBER,
            TokenType.SEMICOLON,
            TokenType.EOF,
        ]
