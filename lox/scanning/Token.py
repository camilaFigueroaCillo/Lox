from typing import Any
from lox.scanning.TokenType import TokenType

class Token():

    def __init__(self, token_type: TokenType, raw_lexeme: str, line: int, literal: Any | None = None):
        self.token_type = token_type
        self.raw_lexeme = raw_lexeme
        self.line = line
        self.literal = literal

    def __str__(self):
        return f"[{self.token_type} '{self.raw_lexeme}' {self.literal}]"

    def __eq__(self, other):
        if not isinstance(other, Token):
            return NotImplemented
        return self.token_type == other.token_type and self.raw_lexeme == other.raw_lexeme and self.line == other.line and self.literal == other.literal
    
    def __repr__(self):
        return self.__str__()

