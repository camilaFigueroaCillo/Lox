from lox.scanning.TokenType import TokenType
from typing import List, Any
from lox.scanning.Token import Token
from lox.scanning.constants import SINGLE_CHAR_TOKENS, TWO_CHAR_TOKENS, TokenKeywords

class Scanner:

    def __init__(self, source: str):
        self.tokens: List[Token] = []
        self.source = source
        self.start = 0
        self.current = 0
        self.line = 1
        self.errors: List[tuple] = []

    def scan(self) -> List[Token]:
        while not self._is_at_end():
            self.start = self.current
            self.scan_token()

        self.start = self.current
        self.add_token(TokenType.EOF)

        return self.tokens

    def lexeme(self) -> str:
        return self.source[self.start:self.current]

    def add_token(self, token_type: TokenType, literal: Any = None) -> None:
        self.tokens.append(Token(token_type, self.lexeme(), self.line, literal))

    def _is_at_end(self) -> bool:
        return self.current >= len(self.source)

    def _lookahead(self) -> str:
        if self._is_at_end():
            return "\0"
        return self.source[self.current]

    def _lookahead_next(self) -> str:
        if self.current + 1 >= len(self.source):
            return "\0"
        return self.source[self.current + 1]

    def _advance(self) -> str:
        lookahead = self._lookahead()
        self.current += 1
        return lookahead

    def _match(self, expected: str) -> bool:
        lookahead = self._lookahead()
        if lookahead != expected:
            return False
        self._advance()
        return True

    def _error(self, line: int, message: str) -> None:
        self.errors.append((line, message))

    def scan_token(self):
        c = self._advance()

        is_digit = lambda c: c in "0123456789"
        is_alpha = lambda c: str.isalpha(c) or c == "_"
        is_alphanum = lambda c: str.isalnum(c) or c == "_"

        if c in SINGLE_CHAR_TOKENS:
            self.add_token(SINGLE_CHAR_TOKENS[c])
            return

        if c in TWO_CHAR_TOKENS:
            short_type, long_type = TWO_CHAR_TOKENS[c]
            self.add_token(long_type if self._match("=") else short_type)
            return

        match c:
            case " " | "\r" | "\t":
                pass

            case "\n":
                self.line += 1

            case "/":
                if self._match("/"):
                    while not self._is_at_end() and self._lookahead() != "\n":
                        self._advance()
                elif self._match("="):
                    self.add_token(TokenType.SLASH_EQUAL)
                else:
                    self.add_token(TokenType.SLASH)

            case '"':
                while not self._is_at_end() and self._lookahead() != '"':
                    if self._lookahead() == "\n":
                        self.line += 1
                    self._advance()

                if self._is_at_end():
                    self._error(self.line, f"Unterminated string: `{self.lexeme()}`")
                    return

                self._advance()
                strvalue = self.source[self.start + 1 : self.current - 1]
                self.add_token(TokenType.STRING, literal=strvalue)

            case _ if is_digit(c):
                while is_digit(self._lookahead()):
                    self._advance()

                # The dot belongs to the number only if a digit follows it,
                # so `123.` scans as NUMBER and DOT instead of a broken number
                if self._lookahead() == "." and is_digit(self._lookahead_next()):
                    self._advance()
                    while is_digit(self._lookahead()):
                        self._advance()

                value = float(self.lexeme())
                self.add_token(TokenType.NUMBER, literal=value)

            case _ if is_alpha(c):
                while not self._is_at_end() and is_alphanum(self._lookahead()):
                    self._advance()
                lexeme = self.lexeme()
                if lexeme in TokenKeywords:
                    self.add_token(TokenKeywords[lexeme])
                else:
                    self.add_token(TokenType.IDENTIFIER)

            case _:
                self._error(self.line, f"Unexpected character: `{c}`")