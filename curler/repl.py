"""Interactive Paperback shell."""

from __future__ import annotations

import shlex
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from .fetcher import FetchError, FetchResult, fetch
from .formatter import format_html
from .history import History, HistoryEntry
from .parser import parse_html
from .renderer import build_save_text, format_body
from .style import Stylizer
from .url import UrlError, normalize_url

HELP_TEXT = """Commands:
  <url>                         Fetch a URL and print a readable page
  go <n>                        Follow link number N from the current page
  links                         List links on the current page
  post <url> <data>             Post data to a URL
  save [--headers] <path>       Save current page to a file (overwrites)
  back                          Go back in history
  forward                       Go forward in history
  headers                       Show headers from the current page
  raw                           Reprint the raw HTML of the current page
  pretty                        Reprint the current page with readable HTML indentation
  cookies                       Show cookies in the session jar
  clear-cookies                 Clear the session cookie jar
  help                          Show this help
  quit/exit                     Exit Curler
"""


InputFunc = Callable[[str], str]
FetchFunc = Callable[..., FetchResult]


PAGE_NOT_LOADED = "No page loaded."


def _session_jar(cookie_jar: str | None) -> tuple[str, bool]:
    """Return (path, owned). owned=True means we created a temp file."""
    if cookie_jar is not None:
        return cookie_jar, False
    tmp = tempfile.NamedTemporaryFile(
        prefix="curler-cookies-",
        suffix=".txt",
        delete=False,
    )
    tmp.close()
    return tmp.name, True


def _cleanup_jar(jar_path: str, owned: bool) -> None:
    if owned:
        Path(jar_path).unlink(missing_ok=True)


def _require_page(history: History, error: TextIO) -> HistoryEntry | None:
    entry = history.current
    if entry is None:
        print(PAGE_NOT_LOADED, file=error)
    return entry


def _cmd_help(*, output: TextIO) -> None:
    print(HELP_TEXT, end="", file=output)


def _cmd_headers(history: History, output: TextIO, error: TextIO) -> None:
    entry = _require_page(history, error)
    if entry is not None:
        print(entry.headers, end="", file=output)


def _cmd_raw(history: History, output: TextIO, error: TextIO) -> None:
    entry = _require_page(history, error)
    if entry is not None:
        print(entry.body, end="", file=output)


def _cmd_pretty(history: History, output: TextIO, error: TextIO) -> None:
    entry = _require_page(history, error)
    if entry is not None:
        print(format_html(entry.body), end="", file=output)


def _cmd_links(current_page, output: TextIO, error: TextIO) -> None:
    page = current_page()
    if page is None:
        print(PAGE_NOT_LOADED, file=error)
        return
    if not page.links:
        print("No links found.", file=output)
        return
    for link in page.links:
        print(f"  [{link.number}] {link.text} ({link.href})", file=output)


def _cmd_go(command, current_page, do_fetch, push_result, error: TextIO) -> None:
    page = current_page()
    if page is None:
        print(PAGE_NOT_LOADED, file=error)
        return
    try:
        number = int(command.split(maxsplit=1)[1])
    except (IndexError, ValueError):
        print("Usage: go <n>", file=error)
        return
    link = next((item for item in page.links if item.number == number), None)
    if link is None:
        print(f"Link {number} not found.", file=error)
        return
    try:
        result = do_fetch(link.href)
    except (UrlError, FetchError) as exc:
        print(f"curler: {exc}", file=error)
        return
    push_result(result)


def _cmd_back(history: History, show_parsed, error: TextIO) -> None:
    if not history.can_go_back():
        print("No previous page.", file=error)
        return
    history.back()
    show_parsed()


def _cmd_forward(history: History, show_parsed, error: TextIO) -> None:
    if not history.can_go_forward():
        print("No next page.", file=error)
        return
    history.forward()
    show_parsed()


def _cmd_fetch_url(
    command: str,
    *,
    do_fetch: FetchFunc,
    push_result: Callable[[FetchResult], None],
    error: TextIO,
) -> None:
    try:
        url = normalize_url(command)
        result = do_fetch(url)
    except (UrlError, FetchError) as exc:
        print(f"curler: {exc}", file=error)
        return
    push_result(result)


def _cmd_cookies(jar_path: str, output: TextIO) -> None:
    path = Path(jar_path)
    if not path.exists() or path.stat().st_size == 0:
        print("No cookies.", file=output)
        return
    print(path.read_text(), end="", file=output)


def _cmd_clear_cookies(jar_path: str, output: TextIO) -> None:
    Path(jar_path).write_text("")
    print("Cookies cleared.", file=output)


def _cmd_post(command, do_fetch, push_result, error: TextIO) -> None:
    # "post example.com/api a=1" -> ["post", "example.com/api", "a=1"]
    parts = command.split(maxsplit=2)
    if len(parts) != 3:
        print("Usage: post <url> <data>", file=error)
        return

    _, raw_url, data = parts
    try:
        url = normalize_url(raw_url)
        result = do_fetch(url, method="POST", data=data)
    except (UrlError, FetchError) as exc:
        print(f"curler: {exc}", file=error)
        return
    push_result(result)


def _cmd_save(command: str, history: History, output: TextIO, error: TextIO) -> None:
    entry = _require_page(history, error)
    if entry is None:
        return
        
    try:
        parts = shlex.split(command)
    except ValueError as exc:
        print(f"curler: {exc}", file=error)
        return
    
    include_headers = False
    args = parts[1:]
    if args and args[0] == "--headers":
        include_headers = True
        args = args[1:]

    if len(args) != 1:
        print("Usage: save [--headers] <path>", file=error)
        return

    path = args[0]
    text = build_save_text(
        url=entry.url,
        headers=entry.headers,
        body=entry.body,
        include_headers=include_headers,
    )
    try:
        Path(path).write_text(text, encoding="utf-8")
    except OSError as exc:
        print(f"curler: {exc}", file=error)
        return
    
    sty = Stylizer.auto(stream=output)
    print(sty.bold(f"Saved on {path}"), file=output)


def _handle_command(
    command: str,
    *,
    simple: dict,
    current_page,
    do_fetch,
    push_result,
    history: History,
    output: TextIO,
    error: TextIO,
) -> int | None:
    """Retorna código de saída se deve encerrar; None se deve continuar."""
    if not command:
        return None
    if command in ["quit", "exit"]:
        return 0
    if command in simple:
        simple[command]()
        return None
    if command.startswith("go "):
        _cmd_go(command, current_page, do_fetch, push_result, error)
        return None
    if command.startswith("post "):
        _cmd_post(command, do_fetch, push_result, error)
        return None
    if command == "save" or command.startswith("save "):
        _cmd_save(command, history, output, error)
        return None
    _cmd_fetch_url(command, do_fetch=do_fetch, push_result=push_result, error=error)
    return None


def _read_command(input_func, output) -> tuple[str | None, int | None]:
    try:
        return input_func("curler> ").strip(), None
    except EOFError:
        print(file=output)
        return None, 0
    except KeyboardInterrupt:
        print(file=output)
        return None, 130


def run_repl(
    *,
    input_func: InputFunc = input,
    output: TextIO = sys.stdout,
    error: TextIO = sys.stderr,
    fetch_func: FetchFunc | None = None,
    cookie_jar: str | None = None,
) -> int:
    """Run the Curler Paperback REPL."""
    history = History()
    jar_path, jar_owned = _session_jar(cookie_jar)

    def default_fetch(
        url: str,
        *,
        method: str | None = None,
        data: str | None = None,
    ) -> FetchResult:
        return fetch(
            url, 
            cookie=jar_path,
            cookie_jar=jar_path,
            method=method, 
            data=data,
            )
        
    do_fetch = fetch_func if fetch_func is not None else default_fetch
    print("Curler Paperback. Type help for commands.", file=output)

    def current_page():
        entry = history.current
        if entry is None:
            return None
        return parse_html(entry.body, base_url=entry.url)

    def show_parsed() -> None:
        entry = history.current
        if entry is None:
            return
        result = FetchResult(url=entry.url, headers=entry.headers, body=entry.body)
        print(format_body(result, show_links_hint=True, output=output), end="", file=output)

    def push_result(result: FetchResult) -> None:
        history.push(
            HistoryEntry(url=result.url, headers=result.headers, body=result.body)
        )
        show_parsed()


    simple = {
        "help": lambda: _cmd_help(output=output),
        "headers": lambda: _cmd_headers(history, output, error),
        "raw": lambda: _cmd_raw(history, output, error),
        "pretty": lambda: _cmd_pretty(history, output, error),
        "links": lambda: _cmd_links(current_page, output, error),
        "back": lambda: _cmd_back(history, show_parsed, error),
        "forward": lambda: _cmd_forward(history, show_parsed, error),
        "cookies": lambda: _cmd_cookies(jar_path, output),
        "clear-cookies": lambda: _cmd_clear_cookies(jar_path, output),
    }

    try:
        while True:
            command, read_exit = _read_command(input_func, output)
            if read_exit is not None:
                return read_exit

            exit_code = _handle_command(
                command, 
                simple=simple, 
                current_page=current_page, 
                do_fetch=do_fetch, 
                push_result=push_result,
                history=history,
                output=output,
                error=error
            )
            if exit_code is not None:
                return exit_code
    finally:
        _cleanup_jar(jar_path, jar_owned)
