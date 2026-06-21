"""
MiniLang lexical analyzer (scanner).

Reads source text character by character, groups characters into tokens,
detects lexical errors, and optionally feeds tokens to the symbol table.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from minilang.keywords import KEYWORDS
from minilang.delimiter_validator import StructureError, validate_delimiters
from minilang.symbol_table import SymbolTable
from minilang.tokens import Token, TokenType


@dataclass
class LexerResult:
    """Output produced by a complete scan of the source program."""

    tokens: list[Token] = field(default_factory=list)
    errors: list[Token] = field(default_factory=list)
    structure_errors: list[StructureError] = field(default_factory=list)
    symbol_table: SymbolTable = field(default_factory=SymbolTable)

    @property
    def has_errors(self) -> bool:
        return (
            bool(self.errors)
            or bool(self.structure_errors)
            or bool(self.symbol_table.errors)
        )

    @property
    def all_error_messages(self) -> list[str]:
        messages: list[str] = []
        for token in self.errors:
            message = token.error_message or f"Lexical error near '{token.lexeme}'"
            messages.append(
                f"Line {token.line}, Column {token.column}: {message}"
            )
        messages.extend(str(error) for error in self.structure_errors)
        messages.extend(str(error) for error in self.symbol_table.errors)
        return messages


class Lexer:
    """
    Tokenizes MiniLang source code.

    The lexer maintains line/column counters for precise error reporting
    and implements the longest-match rule for multi-character operators.
    """

    def __init__(self, source: str) -> None:
        self._source = source
        self._length = len(source)
        self._index = 0
        self._line = 1
        self._column = 1
        self._tokens: list[Token] = []
        self._errors: list[Token] = []

    def scan(self, build_symbol_table: bool = True) -> LexerResult:
        """Tokenize the entire source and return tokens, errors, and symbols."""
        symbol_table = SymbolTable()

        while not self._is_at_end():
            self._skip_whitespace_and_comments()
            if self._is_at_end():
                break

            start_line, start_column = self._line, self._column
            token = self._next_token()

            if token.type == TokenType.ERROR:
                token = self._enhance_error_token(token)
                self._errors.append(token)
            else:
                self._tokens.append(token)
                if build_symbol_table:
                    symbol_table.process_token(token)

        eof = Token(TokenType.EOF, "", self._line, self._column)
        self._tokens.append(eof)

        structure_errors = validate_delimiters(self._tokens)

        return LexerResult(
            tokens=self._tokens,
            errors=self._errors,
            structure_errors=structure_errors,
            symbol_table=symbol_table,
        )

    def _enhance_error_token(self, token: Token) -> Token:
        """Add print-context hints for string errors inside print(...)."""
        if not token.error_message or "Unterminated string" not in token.error_message:
            return token

        if len(self._tokens) >= 2:
            prev = self._tokens[-1]
            before = self._tokens[-2]
            if before.type == TokenType.PRINT and prev.type == TokenType.LEFT_PAREN:
                suffix = (
                    " Inside print(...): ensure the string has a closing '\"' "
                    "and the call ends with ')'."
                )
                return Token(
                    token.type,
                    token.lexeme,
                    token.line,
                    token.column,
                    literal=token.literal,
                    error_message=token.error_message + suffix,
                )
        return token

    def _next_token(self) -> Token:
        start_line, start_column = self._line, self._column
        char = self._advance()

        # Single-character tokens and starters.
        simple_map = {
            "(": TokenType.LEFT_PAREN,
            ")": TokenType.RIGHT_PAREN,
            "{": TokenType.LEFT_BRACE,
            "}": TokenType.RIGHT_BRACE,
            ";": TokenType.SEMICOLON,
            ",": TokenType.COMMA,
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
        }
        if char in simple_map and char != "/":
            return Token(simple_map[char], char, start_line, start_column)

        if char == "/":
            if self._match("/"):
                self._skip_line_comment()
                return self._next_token()
            return Token(TokenType.SLASH, "/", start_line, start_column)

        if char == "=":
            if self._match("="):
                return Token(TokenType.EQUAL_EQUAL, "==", start_line, start_column)
            return Token(TokenType.ASSIGN, "=", start_line, start_column)

        if char == "!":
            if self._match("="):
                return Token(TokenType.BANG_EQUAL, "!=", start_line, start_column)
            return self._error_token(
                "Unexpected character '!'. MiniLang uses '!=' for inequality; "
                "logical NOT is not part of this language.",
                start_line,
                start_column,
                "!",
            )

        if char == "<":
            if self._match("="):
                return Token(TokenType.LESS_EQUAL, "<=", start_line, start_column)
            return Token(TokenType.LESS, "<", start_line, start_column)

        if char == ">":
            if self._match("="):
                return Token(TokenType.GREATER_EQUAL, ">=", start_line, start_column)
            return Token(TokenType.GREATER, ">", start_line, start_column)

        if char == '"':
            return self._string(start_line, start_column)

        if self._is_digit(char):
            return self._number(char, start_line, start_column)

        if self._is_alpha(char) or char == "_":
            return self._identifier(start_line, start_column)

        return self._error_token(
            f"Invalid character '{char}' (code {ord(char)}). "
            "MiniLang identifiers start with a letter or '_'; "
            "strings use double quotes; statements end with ';'.",
            start_line,
            start_column,
            char,
        )

    def _string(self, start_line: int, start_column: int) -> Token:
        value: list[str] = []
        while not self._is_at_end() and self._peek() != '"':
            if self._peek() == "\n":
                return self._error_token(
                    "Unterminated string literal: newline found before closing '\"'.",
                    start_line,
                    start_column,
                    '"' + "".join(value),
                )
            if self._peek() == "\\":
                self._advance()
                if self._is_at_end():
                    break
                escaped = self._advance()
                escape_map = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}
                value.append(escape_map.get(escaped, escaped))
            else:
                value.append(self._advance())

        if self._is_at_end():
            return self._error_token(
                "Unterminated string literal: reached end of file before closing '\"'.",
                start_line,
                start_column,
                '"' + "".join(value),
            )

        self._advance()  # closing quote
        lexeme = '"' + "".join(value) + '"'
        return Token(
            TokenType.STRING,
            lexeme,
            start_line,
            start_column,
            literal="".join(value),
        )

    def _number(self, first: str, start_line: int, start_column: int) -> Token:
        digits = [first]
        while self._is_digit(self._peek()):
            digits.append(self._advance())

        is_float = False
        if self._peek() == "." and self._is_digit(self._peek_next()):
            is_float = True
            digits.append(self._advance())  # consume '.'
            while self._is_digit(self._peek()):
                digits.append(self._advance())

        if self._peek() == ".":
            # Second dot — invalid float like 12.34.56
            bad = "".join(digits)
            while self._is_digit(self._peek()) or self._peek() == ".":
                bad += self._advance()
            return self._error_token(
                f"Invalid numeric literal '{bad}': a float may contain only one decimal point.",
                start_line,
                start_column,
                bad,
            )

        lexeme = "".join(digits)
        if is_float:
            return Token(
                TokenType.FLOAT,
                lexeme,
                start_line,
                start_column,
                literal=float(lexeme),
            )
        return Token(
            TokenType.INTEGER,
            lexeme,
            start_line,
            start_column,
            literal=int(lexeme),
        )

    def _identifier(self, start_line: int, start_column: int) -> Token:
        start_index = self._index - 1
        while self._is_alphanumeric(self._peek()):
            self._advance()
        lexeme = self._source[start_index : self._index]

        lower = lexeme.lower()
        if lower in KEYWORDS:
            token_type = KEYWORDS[lower]
            literal: Optional[bool] = None
            if token_type == TokenType.BOOLEAN:
                literal = lower == "true"
            return Token(token_type, lexeme, start_line, start_column, literal=literal)

        return Token(TokenType.IDENTIFIER, lexeme, start_line, start_column)

    def _skip_whitespace_and_comments(self) -> None:
        while not self._is_at_end():
            char = self._peek()
            if char in " \t\r":
                self._advance()
            elif char == "\n":
                self._advance()
            elif char == "/" and self._peek_next() == "/":
                self._skip_line_comment()
            else:
                break

    def _skip_line_comment(self) -> None:
        while not self._is_at_end() and self._peek() != "\n":
            self._advance()

    def _error_token(
        self,
        message: str,
        line: int,
        column: int,
        lexeme: str,
    ) -> Token:
        return Token(
            TokenType.ERROR,
            lexeme,
            line,
            column,
            error_message=message,
        )

    def _is_at_end(self) -> bool:
        return self._index >= self._length

    def _peek(self) -> str:
        if self._is_at_end():
            return "\0"
        return self._source[self._index]

    def _peek_next(self) -> str:
        if self._index + 1 >= self._length:
            return "\0"
        return self._source[self._index + 1]

    def _advance(self) -> str:
        char = self._source[self._index]
        self._index += 1
        if char == "\n":
            self._line += 1
            self._column = 1
        else:
            self._column += 1
        return char

    def _match(self, expected: str) -> bool:
        if self._is_at_end() or self._source[self._index] != expected:
            return False
        self._advance()
        return True

    @staticmethod
    def _is_digit(char: str) -> bool:
        return char.isdigit()

    @staticmethod
    def _is_alpha(char: str) -> bool:
        return char.isalpha()

    @staticmethod
    def _is_alphanumeric(char: str) -> bool:
        return char.isalnum() or char == "_"
