"""
Token definitions for the MiniLang lexical analyzer.

Each token carries its type, the original lexeme, source position,
and an optional literal value (for numbers, strings, and booleans).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional


class TokenType(Enum):
    """Categories of tokens recognized by the MiniLang lexer."""

    # Literals
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    STRING = "STRING"
    BOOLEAN = "BOOLEAN"

    # Identifiers
    IDENTIFIER = "IDENTIFIER"

    # Type keywords
    INT = "INT"
    FLOAT_TYPE = "FLOAT_TYPE"
    STRING_TYPE = "STRING_TYPE"
    BOOL_TYPE = "BOOL_TYPE"

    # Other keywords
    CONST = "CONST"
    FUNC = "FUNC"
    IF = "IF"
    ELSE = "ELSE"
    WHILE = "WHILE"
    PRINT = "PRINT"
    RETURN = "RETURN"

    # Operators — arithmetic
    PLUS = "PLUS"
    MINUS = "MINUS"
    STAR = "STAR"
    SLASH = "SLASH"
    PERCENT = "PERCENT"

    # Operators — relational
    GREATER = "GREATER"
    LESS = "LESS"
    GREATER_EQUAL = "GREATER_EQUAL"
    LESS_EQUAL = "LESS_EQUAL"
    EQUAL_EQUAL = "EQUAL_EQUAL"
    BANG_EQUAL = "BANG_EQUAL"

    # Assignment
    ASSIGN = "ASSIGN"

    # Delimiters
    SEMICOLON = "SEMICOLON"
    COMMA = "COMMA"
    LEFT_PAREN = "LEFT_PAREN"
    RIGHT_PAREN = "RIGHT_PAREN"
    LEFT_BRACE = "LEFT_BRACE"
    RIGHT_BRACE = "RIGHT_BRACE"

    # Special
    EOF = "EOF"
    ERROR = "ERROR"


# Human-readable labels shown in the GUI token stream.
TOKEN_DISPLAY_NAMES: dict[TokenType, str] = {
    TokenType.INTEGER: "Integer Literal",
    TokenType.FLOAT: "Float Literal",
    TokenType.STRING: "String Literal",
    TokenType.BOOLEAN: "Boolean Literal",
    TokenType.IDENTIFIER: "Identifier",
    TokenType.INT: "Keyword (int)",
    TokenType.FLOAT_TYPE: "Keyword (float)",
    TokenType.STRING_TYPE: "Keyword (string)",
    TokenType.BOOL_TYPE: "Keyword (bool)",
    TokenType.CONST: "Keyword (const)",
    TokenType.FUNC: "Keyword (func)",
    TokenType.IF: "Keyword (if)",
    TokenType.ELSE: "Keyword (else)",
    TokenType.WHILE: "Keyword (while)",
    TokenType.PRINT: "Keyword (print)",
    TokenType.RETURN: "Keyword (return)",
    TokenType.PLUS: "Operator (+)",
    TokenType.MINUS: "Operator (-)",
    TokenType.STAR: "Operator (*)",
    TokenType.SLASH: "Operator (/)",
    TokenType.PERCENT: "Operator (%)",
    TokenType.GREATER: "Operator (>)",
    TokenType.LESS: "Operator (<)",
    TokenType.GREATER_EQUAL: "Operator (>=)",
    TokenType.LESS_EQUAL: "Operator (<=)",
    TokenType.EQUAL_EQUAL: "Operator (==)",
    TokenType.BANG_EQUAL: "Operator (!=)",
    TokenType.ASSIGN: "Operator (=)",
    TokenType.SEMICOLON: "Delimiter (;)",
    TokenType.COMMA: "Delimiter (,)",
    TokenType.LEFT_PAREN: "Delimiter (()",
    TokenType.RIGHT_PAREN: "Delimiter ())",
    TokenType.LEFT_BRACE: "Delimiter ({)",
    TokenType.RIGHT_BRACE: "Delimiter (})",
    TokenType.EOF: "End of File",
    TokenType.ERROR: "Lexical Error",
}


@dataclass(frozen=True)
class Token:
    """A single lexical unit extracted from MiniLang source code."""

    type: TokenType
    lexeme: str
    line: int
    column: int
    literal: Optional[Any] = None
    error_message: Optional[str] = None

    @property
    def display_type(self) -> str:
        return TOKEN_DISPLAY_NAMES.get(self.type, self.type.value)

    def __str__(self) -> str:
        if self.literal is not None:
            return f"{self.display_type} '{self.lexeme}' = {self.literal!r} @ {self.line}:{self.column}"
        return f"{self.display_type} '{self.lexeme}' @ {self.line}:{self.column}"
