"""
Symbol table management for the MiniLang lexical analyzer.

During lexical analysis, identifiers are registered with their declared
kind (variable, constant, function, parameter) and data type when the
lexer can infer them from surrounding tokens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from minilang.tokens import Token, TokenType
from minilang.keywords import TYPE_KEYWORDS, TYPE_NAMES


class SymbolKind(Enum):
    """Classification of symbols stored in the table."""

    VARIABLE = "variable"
    CONSTANT = "constant"
    FUNCTION = "function"
    PARAMETER = "parameter"
    UNKNOWN = "unknown"


@dataclass
class Symbol:
    """One entry in the symbol table."""

    name: str
    kind: SymbolKind
    data_type: str
    scope_level: int
    line: int
    column: int
    scope_name: str = "global"

    def __str__(self) -> str:
        return (
            f"{self.name} | {self.kind.value} | {self.data_type} | "
            f"scope={self.scope_name} (level {self.scope_level}) | "
            f"line {self.line}, col {self.column}"
        )


@dataclass
class SymbolTableError:
    """Semantic-style error detected while building the symbol table."""

    message: str
    line: int
    column: int
    symbol_name: str = ""

    def __str__(self) -> str:
        location = f"Line {self.line}, Column {self.column}"
        if self.symbol_name:
            return f"{location}: {self.message} (symbol: '{self.symbol_name}')"
        return f"{location}: {self.message}"


@dataclass
class SymbolTable:
    """
    Scoped symbol table with stack-based scope management.

    Scopes are pushed when '{' is encountered and popped on '}'.
    """

    _scopes: list[dict[str, Symbol]] = field(default_factory=list)
    _scope_names: list[str] = field(default_factory=list)
    errors: list[SymbolTableError] = field(default_factory=list)
    _pending_type: Optional[str] = None
    _pending_const: bool = False
    _expect_identifier: bool = False
    _expect_func_name: bool = False
    _in_parameter_list: bool = False
    _func_param_scope: bool = False

    def __post_init__(self) -> None:
        self._push_scope("global")

    @property
    def current_scope_level(self) -> int:
        return len(self._scopes) - 1

    @property
    def current_scope_name(self) -> str:
        return self._scope_names[-1] if self._scope_names else "global"

    def _push_scope(self, name: str) -> None:
        self._scopes.append({})
        self._scope_names.append(name)

    def _pop_scope(self) -> None:
        if len(self._scopes) > 1:
            self._scopes.pop()
            self._scope_names.pop()

    def enter_block(self) -> None:
        """Begin a new block scope (triggered by '{')."""
        parent = self.current_scope_name
        block_name = f"{parent}::block_{self.current_scope_level + 1}"
        self._push_scope(block_name)

    def exit_block(self) -> None:
        """Leave the current block scope (triggered by '}')."""
        self._pop_scope()
        self._in_parameter_list = False

    def define(
        self,
        name: str,
        kind: SymbolKind,
        data_type: str,
        line: int,
        column: int,
    ) -> None:
        """Insert a symbol into the current scope, reporting duplicates."""
        scope = self._scopes[-1]
        if name in scope:
            existing = scope[name]
            self.errors.append(
                SymbolTableError(
                    message=(
                        f"Duplicate definition of '{name}' in scope "
                        f"'{self.current_scope_name}'. "
                        f"Previously declared as {existing.kind.value} "
                        f"at line {existing.line}, column {existing.column}."
                    ),
                    line=line,
                    column=column,
                    symbol_name=name,
                )
            )
            return

        scope[name] = Symbol(
            name=name,
            kind=kind,
            data_type=data_type,
            scope_level=self.current_scope_level,
            line=line,
            column=column,
            scope_name=self.current_scope_name,
        )

    def lookup(self, name: str) -> Optional[Symbol]:
        """Search from innermost scope outward."""
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return None

    def all_symbols(self) -> list[Symbol]:
        """Return every symbol across all scopes (for display)."""
        seen: set[tuple[str, str]] = set()
        result: list[Symbol] = []
        for scope, scope_name in zip(self._scopes, self._scope_names):
            for symbol in scope.values():
                key = (symbol.name, scope_name)
                if key not in seen:
                    seen.add(key)
                    result.append(symbol)
        return result

    def process_token(self, token: Token) -> None:
        """
        Update symbol table state based on the current token.

        Uses simple finite-state expectations rather than full parsing,
        which is sufficient to demonstrate lexical-phase symbol collection.
        """
        if token.type == TokenType.ERROR:
            return

        if token.type == TokenType.LEFT_BRACE:
            self.enter_block()
            self._reset_declaration_state()
            return

        if token.type == TokenType.RIGHT_BRACE:
            self.exit_block()
            self._reset_declaration_state()
            return

        if token.type == TokenType.CONST:
            self._pending_const = True
            self._expect_identifier = False
            return

        if token.type in TYPE_KEYWORDS:
            self._pending_type = TYPE_NAMES[token.type]
            self._expect_identifier = True
            return

        if token.type == TokenType.FUNC:
            self._expect_func_name = True
            self._pending_const = False
            self._pending_type = None
            return

        if token.type == TokenType.IDENTIFIER:
            if self._expect_func_name:
                self.define(
                    name=token.lexeme,
                    kind=SymbolKind.FUNCTION,
                    data_type="void",
                    line=token.line,
                    column=token.column,
                )
                self._expect_func_name = False
                self._func_param_scope = True
                return

            if self._expect_identifier and self._pending_type:
                kind = SymbolKind.CONSTANT if self._pending_const else SymbolKind.VARIABLE
                if self._in_parameter_list:
                    kind = SymbolKind.PARAMETER
                self.define(
                    name=token.lexeme,
                    kind=kind,
                    data_type=self._pending_type,
                    line=token.line,
                    column=token.column,
                )
                self._reset_declaration_state()
                return

            # Use of an undefined identifier — informational at lexer stage.
            if self.lookup(token.lexeme) is None:
                self.define(
                    name=token.lexeme,
                    kind=SymbolKind.UNKNOWN,
                    data_type="unknown",
                    line=token.line,
                    column=token.column,
                )
            return

        if token.type == TokenType.LEFT_PAREN:
            if self._func_param_scope:
                self._push_scope(f"{self.current_scope_name}::params")
                self._in_parameter_list = True
            elif not self._expect_func_name:
                self._in_parameter_list = True
            return

        if token.type == TokenType.RIGHT_PAREN:
            self._in_parameter_list = False
            if self._func_param_scope:
                self._pop_scope()
                self._func_param_scope = False
            return

        if token.type == TokenType.SEMICOLON:
            self._reset_declaration_state()

        if token.type == TokenType.ASSIGN and self._expect_identifier:
            # `type name = value` — identifier was already handled or follows next.
            pass

    def _reset_declaration_state(self) -> None:
        self._pending_type = None
        self._pending_const = False
        self._expect_identifier = False
        self._expect_func_name = False
        self._func_param_scope = False
