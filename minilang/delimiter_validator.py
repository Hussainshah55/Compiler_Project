"""
Delimiter balance validation for MiniLang source.

After tokenization, checks that parentheses and braces are properly
matched. This catches errors such as print("text" without a closing ')'.
"""

from __future__ import annotations

from dataclasses import dataclass

from minilang.tokens import Token, TokenType


@dataclass(frozen=True)
class StructureError:
    """Unmatched or unexpected delimiter detected after tokenization."""

    message: str
    line: int
    column: int

    def __str__(self) -> str:
        return f"Line {self.line}, Column {self.column}: {self.message}"


def validate_delimiters(tokens: list[Token]) -> list[StructureError]:
    """
    Verify '(' ')' and '{' '}' are balanced across the token stream.

    Tracks print(...) calls so missing ')' after a string argument
    produces a clear, statement-specific message.
    """
    errors: list[StructureError] = []
    # (delimiter type, line, column, is_print_argument_list)
    stack: list[tuple[TokenType, int, int, bool]] = []
    previous: Token | None = None

    for token in tokens:
        if token.type == TokenType.EOF:
            break
        if token.type == TokenType.ERROR:
            continue

        if token.type == TokenType.LEFT_PAREN:
            is_print_call = previous is not None and previous.type == TokenType.PRINT
            stack.append((TokenType.LEFT_PAREN, token.line, token.column, is_print_call))

        elif token.type == TokenType.LEFT_BRACE:
            stack.append((TokenType.LEFT_BRACE, token.line, token.column, False))

        elif token.type == TokenType.RIGHT_PAREN:
            if not stack or stack[-1][0] != TokenType.LEFT_PAREN:
                errors.append(
                    StructureError(
                        "Unexpected ')': no matching '('.",
                        token.line,
                        token.column,
                    )
                )
            else:
                stack.pop()

        elif token.type == TokenType.RIGHT_BRACE:
            if not stack or stack[-1][0] != TokenType.LEFT_BRACE:
                errors.append(
                    StructureError(
                        "Unexpected '}': no matching '{'.",
                        token.line,
                        token.column,
                    )
                )
            else:
                stack.pop()

        previous = token

    for delim_type, line, column, is_print_call in reversed(stack):
        if delim_type == TokenType.LEFT_PAREN:
            if is_print_call:
                message = (
                    "Missing ')' to close print(...) call. "
                    "Check that the string has closing quotes and the "
                    "statement ends with ')'."
                )
            else:
                message = "Missing ')' to close '('."
        else:
            message = "Missing '}' to close '{'."

        errors.append(StructureError(message, line, column))

    return errors
