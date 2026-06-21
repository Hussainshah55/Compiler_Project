"""
Tkinter GUI for the MiniLang lexical analyzer.

Provides source input (manual typing and file loading), token stream
visualization, symbol table display, and lexical error reporting.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from pathlib import Path
from typing import Optional

from minilang.lexer import Lexer, LexerResult
from minilang.tokens import Token, TokenType


class LexicalAnalyzerApp:
    """Main application window."""

    APP_TITLE = "MiniLang Lexical Analyzer"
    DEFAULT_SAMPLE = """// Sample MiniLang program
func add(int a, int b)
{
    return a + b;
}

int marks = 90;
const int MAX = 100;

if (marks > 50)
{
    print("Pass");
}
else
{
    print("Fail");
}

while (count < 10)
{
    count = count + 1;
}
"""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(self.APP_TITLE)
        self.root.minsize(960, 640)
        self._current_file: Optional[Path] = None
        self._last_result: Optional[LexerResult] = None

        self._configure_style()
        self._build_menu()
        self._build_layout()
        self._load_sample()

    def _configure_style(self) -> None:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Title.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Status.TLabel", font=("Segoe UI", 9))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New", command=self._new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open...", command=self._open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save Source As...", command=self._save_file)
        file_menu.add_separator()
        file_menu.add_command(label="Load Sample", command=self._load_sample)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        analyze_menu = tk.Menu(menubar, tearoff=0)
        analyze_menu.add_command(
            label="Analyze (Tokenize)",
            command=self._run_analysis,
            accelerator="F5",
        )
        analyze_menu.add_command(label="Clear Results", command=self._clear_results)
        menubar.add_cascade(label="Analyze", menu=analyze_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About MiniLang Lexer", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)
        self.root.bind("<Control-n>", lambda _event: self._new_file())
        self.root.bind("<Control-o>", lambda _event: self._open_file())
        self.root.bind("<F5>", lambda _event: self._run_analysis())

    def _build_layout(self) -> None:
        main = ttk.PanedWindow(self.root, orient=tk.VERTICAL)
        main.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        # --- Source panel ---
        source_frame = ttk.LabelFrame(main, text="Source Code Input", padding=8)
        main.add(source_frame, weight=2)

        toolbar = ttk.Frame(source_frame)
        toolbar.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(toolbar, text="Open File...", command=self._open_file).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(toolbar, text="Load Sample", command=self._load_sample).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(
            toolbar,
            text="Analyze",
            style="Accent.TButton",
            command=self._run_analysis,
        ).pack(side=tk.LEFT)

        self.file_label = ttk.Label(toolbar, text="Untitled", style="Status.TLabel")
        self.file_label.pack(side=tk.RIGHT)

        self.source_text = scrolledtext.ScrolledText(
            source_frame,
            wrap=tk.NONE,
            font=("Consolas", 11),
            undo=True,
            height=12,
        )
        self.source_text.pack(fill=tk.BOTH, expand=True)

        # --- Results notebook ---
        results_frame = ttk.Frame(main)
        main.add(results_frame, weight=3)

        notebook = ttk.Notebook(results_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        # Token stream tab
        token_frame = ttk.Frame(notebook, padding=4)
        notebook.add(token_frame, text="Token Stream")

        token_columns = ("#", "Type", "Lexeme", "Literal", "Line", "Column")
        self.token_tree = ttk.Treeview(
            token_frame,
            columns=token_columns,
            show="headings",
            selectmode=tk.BROWSE,
        )
        for col, width in zip(token_columns, (40, 180, 160, 120, 60, 70)):
            self.token_tree.heading(col, text=col)
            self.token_tree.column(col, width=width, anchor=tk.W)
        token_scroll_y = ttk.Scrollbar(
            token_frame, orient=tk.VERTICAL, command=self.token_tree.yview
        )
        token_scroll_x = ttk.Scrollbar(
            token_frame, orient=tk.HORIZONTAL, command=self.token_tree.xview
        )
        self.token_tree.configure(
            yscrollcommand=token_scroll_y.set,
            xscrollcommand=token_scroll_x.set,
        )
        self.token_tree.grid(row=0, column=0, sticky="nsew")
        token_scroll_y.grid(row=0, column=1, sticky="ns")
        token_scroll_x.grid(row=1, column=0, sticky="ew")
        token_frame.rowconfigure(0, weight=1)
        token_frame.columnconfigure(0, weight=1)

        self.token_summary = ttk.Label(token_frame, text="", style="Status.TLabel")
        self.token_summary.grid(row=2, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # Symbol table tab
        symbol_frame = ttk.Frame(notebook, padding=4)
        notebook.add(symbol_frame, text="Symbol Table")

        symbol_columns = ("Name", "Kind", "Type", "Scope", "Level", "Line", "Column")
        self.symbol_tree = ttk.Treeview(
            symbol_frame,
            columns=symbol_columns,
            show="headings",
            selectmode=tk.BROWSE,
        )
        for col, width in zip(symbol_columns, (120, 100, 80, 160, 50, 50, 60)):
            self.symbol_tree.heading(col, text=col)
            self.symbol_tree.column(col, width=width, anchor=tk.W)
        symbol_scroll = ttk.Scrollbar(
            symbol_frame, orient=tk.VERTICAL, command=self.symbol_tree.yview
        )
        self.symbol_tree.configure(yscrollcommand=symbol_scroll.set)
        self.symbol_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        symbol_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.symbol_summary = ttk.Label(symbol_frame, text="", style="Status.TLabel")
        self.symbol_summary.pack(anchor="w", pady=(6, 0))

        # Errors tab
        error_frame = ttk.Frame(notebook, padding=4)
        notebook.add(error_frame, text="Lexical Errors")

        self.error_text = scrolledtext.ScrolledText(
            error_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            state=tk.DISABLED,
            height=10,
        )
        self.error_text.pack(fill=tk.BOTH, expand=True)

        # Internal workings tab
        workings_frame = ttk.Frame(notebook, padding=8)
        notebook.add(workings_frame, text="How It Works")

        workings = scrolledtext.ScrolledText(
            workings_frame,
            wrap=tk.WORD,
            font=("Segoe UI", 10),
            state=tk.DISABLED,
        )
        workings.pack(fill=tk.BOTH, expand=True)
        self._set_text(
            workings,
            self._workings_documentation(),
            readonly=True,
        )

        # Status bar
        self.status_var = tk.StringVar(value="Ready. Enter source code and press Analyze (F5).")
        status = ttk.Label(
            self.root,
            textvariable=self.status_var,
            relief=tk.SUNKEN,
            anchor=tk.W,
            padding=(8, 4),
            style="Status.TLabel",
        )
        status.pack(fill=tk.X, side=tk.BOTTOM)

    def _workings_documentation(self) -> str:
        return """MiniLang Lexical Analyzer — Internal Working

1. CHARACTER SCANNING
   The lexer reads source code one character at a time, tracking line and
   column numbers for every token and error.

2. WHITESPACE & COMMENTS
   Spaces, tabs, and newlines are skipped. Line comments starting with //
   are ignored (extension for readability).

3. LONGEST-MATCH RULE
   Multi-character operators (==, !=, <=, >=) are recognized before single-
   character tokens (<, >, =).

4. TOKEN CATEGORIES
   • Keywords: int, float, string, bool, const, func, if, else, while,
     print, return, true, false
   • Identifiers: letters/underscore followed by alphanumeric/underscore
   • Literals: integers, floats (one decimal point), double-quoted strings
   • Operators: + - * / %  > < >= <= == !=
   • Delimiters: ( ) { } ; ,

5. LEXICAL ERROR DETECTION
   • Invalid characters (e.g. @, #)
   • Unterminated string literals
   • Malformed numeric literals (multiple decimal points)
   • Lone '!' (MiniLang uses != only)

6. SYMBOL TABLE MANAGEMENT
   As tokens are emitted, the symbol table:
   • Pushes a new scope on '{', pops on '}'
   • Records variables (type name), constants (const type name),
     functions (func name), and parameters (inside parentheses)
   • Detects duplicate definitions within the same scope

7. OUTPUT
   Press Analyze (F5) to run the scanner and view the token stream,
   symbol table, and any errors in the tabs above.
"""

    def _load_sample(self) -> None:
        self.source_text.delete("1.0", tk.END)
        self.source_text.insert("1.0", self.DEFAULT_SAMPLE)
        self._current_file = None
        self.file_label.config(text="Sample program")
        self.status_var.set("Sample MiniLang program loaded.")

    def _new_file(self) -> None:
        self.source_text.delete("1.0", tk.END)
        self._current_file = None
        self.file_label.config(text="Untitled")
        self._clear_results()
        self.status_var.set("New file created.")

    def _open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Open MiniLang Source File",
            filetypes=[
                ("MiniLang files", "*.ml *.minilang"),
                ("Text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Open File", f"Could not read file:\n{exc}")
            return

        self.source_text.delete("1.0", tk.END)
        self.source_text.insert("1.0", content)
        self._current_file = Path(path)
        self.file_label.config(text=str(self._current_file))
        self.status_var.set(f"Loaded: {path}")
        self._run_analysis()

    def _save_file(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save MiniLang Source",
            defaultextension=".ml",
            filetypes=[
                ("MiniLang files", "*.ml"),
                ("Text files", "*.txt"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        try:
            Path(path).write_text(self.source_text.get("1.0", tk.END), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Save File", f"Could not save file:\n{exc}")
            return
        self._current_file = Path(path)
        self.file_label.config(text=str(self._current_file))
        self.status_var.set(f"Saved: {path}")

    def _run_analysis(self) -> None:
        source = self.source_text.get("1.0", tk.END)
        if not source.strip():
            messagebox.showinfo("Analyze", "Source code is empty. Enter or load a program first.")
            return

        lexer = Lexer(source)
        result = lexer.scan(build_symbol_table=True)
        self._last_result = result

        self._populate_tokens(result)
        self._populate_symbols(result)
        self._populate_errors(result)

        token_count = sum(1 for token in result.tokens if token.type != TokenType.EOF)
        error_count = len(result.all_error_messages)
        if error_count:
            self.status_var.set(
                f"Analysis complete: {token_count} tokens, {error_count} error(s) found."
            )
        else:
            self.status_var.set(
                f"Analysis complete: {token_count} tokens, no lexical errors."
            )

    def _populate_tokens(self, result: LexerResult) -> None:
        self.token_tree.delete(*self.token_tree.get_children())
        count = 0
        for index, token in enumerate(result.tokens, start=1):
            if token.type == TokenType.EOF:
                continue
            count += 1
            literal = ""
            if token.literal is not None:
                literal = repr(token.literal)
            tags = ()
            if token.type == TokenType.ERROR:
                tags = ("error",)
            self.token_tree.insert(
                "",
                tk.END,
                values=(
                    index,
                    token.display_type,
                    token.lexeme,
                    literal,
                    token.line,
                    token.column,
                ),
                tags=tags,
            )
        self.token_tree.tag_configure("error", foreground="#c0392b")
        self.token_summary.config(text=f"Total tokens (excluding EOF): {count}")

    def _populate_symbols(self, result: LexerResult) -> None:
        self.symbol_tree.delete(*self.symbol_tree.get_children())
        symbols = result.symbol_table.all_symbols()
        for symbol in symbols:
            self.symbol_tree.insert(
                "",
                tk.END,
                values=(
                    symbol.name,
                    symbol.kind.value,
                    symbol.data_type,
                    symbol.scope_name,
                    symbol.scope_level,
                    symbol.line,
                    symbol.column,
                ),
            )
        self.symbol_summary.config(
            text=f"Symbols recorded: {len(symbols)} | "
            f"Current scope depth: {result.symbol_table.current_scope_level + 1}"
        )

    def _populate_errors(self, result: LexerResult) -> None:
        lines: list[str] = []
        for token in result.errors:
            message = token.error_message or "Unknown lexical error"
            lines.append(f"Line {token.line}, Column {token.column}: {message}")
            if token.lexeme:
                lines.append(f"  Near: '{token.lexeme}'")
            lines.append("")

        for table_error in result.symbol_table.errors:
            lines.append(str(table_error))
            lines.append("")

        if not lines:
            lines = ["No lexical or symbol-table errors detected."]

        self._set_text(self.error_text, "\n".join(lines), readonly=True)

    def _clear_results(self) -> None:
        self.token_tree.delete(*self.token_tree.get_children())
        self.symbol_tree.delete(*self.symbol_tree.get_children())
        self._set_text(self.error_text, "", readonly=True)
        self.token_summary.config(text="")
        self.symbol_summary.config(text="")
        self._last_result = None
        self.status_var.set("Results cleared.")

    def _show_about(self) -> None:
        messagebox.showinfo(
            self.APP_TITLE,
            "MiniLang Lexical Analyzer\n\n"
            "Demonstrates compiler front-end phase 1:\n"
            "• Tokenization\n"
            "• Symbol table management\n"
            "• Lexical error detection\n\n"
            "Course: Compiler Construction\n"
            "Language: MiniLang",
        )

    @staticmethod
    def _set_text(widget: scrolledtext.ScrolledText, content: str, readonly: bool = False) -> None:
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert("1.0", content)
        widget.config(state=tk.DISABLED if readonly else tk.NORMAL)


def run_app() -> None:
    """Launch the GUI application."""
    root = tk.Tk()
    LexicalAnalyzerApp(root)
    root.mainloop()
