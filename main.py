#!/usr/bin/env python3
"""
MiniLang Lexical Analyzer — entry point.

Run this module to start the graphical application, or use the CLI
for quick tokenization from the terminal.

Usage:
    python main.py              # Launch GUI
    python main.py --cli FILE   # Print tokens/errors to stdout
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from minilang.lexer import Lexer
from minilang.tokens import TokenType


def run_cli(source_path: Path) -> int:
    """Tokenize a file and print results to the console."""
    try:
        source = source_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Error reading '{source_path}': {exc}", file=sys.stderr)
        return 1

    result = Lexer(source).scan()
    print("=== TOKEN STREAM ===")
    for token in result.tokens:
        if token.type == TokenType.EOF:
            continue
        print(token)

    print("\n=== SYMBOL TABLE ===")
    for symbol in result.symbol_table.all_symbols():
        print(symbol)

    print("\n=== ERRORS ===")
    errors = result.all_error_messages
    if errors:
        for message in errors:
            print(message)
        return 1
    print("None")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MiniLang Lexical Analyzer")
    parser.add_argument(
        "--cli",
        metavar="FILE",
        type=Path,
        help="Analyze a source file in the terminal (no GUI)",
    )
    args = parser.parse_args()

    if args.cli:
        return run_cli(args.cli)

    from gui.app import run_app

    run_app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
