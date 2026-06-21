"""
Reserved words and type keywords for MiniLang.

The lexer uses these maps to distinguish keywords from user identifiers.
"""

from minilang.tokens import TokenType

# Maps lowercase spellings to their token types.
KEYWORDS: dict[str, TokenType] = {
    "int": TokenType.INT,
    "float": TokenType.FLOAT_TYPE,
    "string": TokenType.STRING_TYPE,
    "bool": TokenType.BOOL_TYPE,
    "const": TokenType.CONST,
    "func": TokenType.FUNC,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "print": TokenType.PRINT,
    "return": TokenType.RETURN,
    "true": TokenType.BOOLEAN,
    "false": TokenType.BOOLEAN,
}

TYPE_KEYWORDS: frozenset[TokenType] = frozenset(
    {
        TokenType.INT,
        TokenType.FLOAT_TYPE,
        TokenType.STRING_TYPE,
        TokenType.BOOL_TYPE,
    }
)

TYPE_NAMES: dict[TokenType, str] = {
    TokenType.INT: "int",
    TokenType.FLOAT_TYPE: "float",
    TokenType.STRING_TYPE: "string",
    TokenType.BOOL_TYPE: "bool",
}
