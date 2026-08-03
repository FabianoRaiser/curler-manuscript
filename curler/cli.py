"""Command line interface for Curler Paperback."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from . import __version__
from .fetcher import DEFAULT_TIMEOUT, DEFAULT_USER_AGENT, FetchError, fetch
from .renderer import build_save_text, format_body
from .repl import run_repl
from .style import Stylizer
from .url import UrlError, normalize_url


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="curler",
        description="Curler Paperback: fetch a URL with curl and print a readable page.",
    )
    parser.add_argument("url", nargs="?", help="URL to fetch")
    parser.add_argument(
        "--headers",
        action="store_true",
        help="print response headers instead of the body",
    )
    parser.add_argument(
        "--include-headers",
        action="store_true",
        help="print response headers followed by the body",
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="print the raw HTML body instead of a parsed readable page",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="print the response body with readable HTML indentation",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable ANSI colors in parsed output",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"curler {__version__}",
    )
    parser.add_argument(
        "-H",
        "--header",
        action="append",
        metavar="HEADER",
        help="add a request header (Name: value); repeatable "
             "Not to be confused with --headers (print response headers)",
    )
    parser.add_argument(
        "-b",
        "--cookie",
        metavar="DATA|FILE",
        help="send cookies from string (NAME=VALUE) or file (curl -b)",
    )
    parser.add_argument(
        "-c",
        "--cookie-jar",
        metavar="FILE",
        help="write cookies to file after the request (curl -c)",
    )
    parser.add_argument(
        "--jar",
        metavar="FILE",
        help="read and write cookies using the same file (-b and -c)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        metavar="SECONDS",
        help=f"max time for the request in seconds (default: {DEFAULT_TIMEOUT}; 0 = no limit)",
    )
    parser.add_argument(
        "-A",
        "--user-agent",
        default=DEFAULT_USER_AGENT,
        metavar="STRING",
        help=f"User-Agent header (default: {DEFAULT_USER_AGENT})",
    )
    parser.add_argument(
        "-X",
        "--method",
        metavar="METHOD",
        help="HTTP method to use (default: GET)",
    )
    parser.add_argument(
        "--data",
        metavar="DATA",
        help="HTTP POST data to send",
    )
    parser.add_argument(
        "--data-file",
        metavar="FILE",
        help="read request body from FILE (curl --data @FILE)",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="write response to FILE (overwrites); still prints to the terminal",
    )
    return parser


def args_data_warnings_and_errors(
    args: argparse.Namespace,
    parser: argparse.ArgumentParser,
    error: TextIO,
) -> None:
    if args.data is not None and args.data_file is not None:
        parser.error("--data and --data-file cannot be used together")

    has_body = args.data is not None or args.data_file is not None
    method = args.method
    if (
        has_body
        and method is not None
        and method.upper() == "GET"
    ):
        print(
            "curler: warning: GET with a request body is unusual; "
            "use only for legacy/debug systems. ",
            file=error,
        )
    
    if args.url is None and (args.data is not None or args.data_file is not None):
        parser.error("URL is required when using --data or --data-file")


def main(
    argv: Sequence[str] | None = None,
    *,
    output: TextIO = sys.stdout,
    error: TextIO = sys.stderr,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.headers and args.include_headers:
        parser.error("--headers and --include-headers cannot be used together")
    if args.headers and args.pretty:
        parser.error("--headers and --pretty cannot be used together")
    args_data_warnings_and_errors(args, parser, error)
    if args.output is not None and args.url is None:
        parser.error("URL is required when using -o/--output")

    if args.url is None:
        return run_repl(output=output, error=error)


    try:
        url = normalize_url(args.url)

        if args.jar and (args.cookie is not None or args.cookie_jar is not None):
            parser.error("--jar cannot be used with --cookie or --cookie-jar")

        cookie = args.cookie
        cookie_jar = args.cookie_jar
        if args.jar is not None:
            cookie = args.jar
            cookie_jar = args.jar

        result = fetch(
            url, 
            headers=args.header,
            cookie=cookie,
            cookie_jar=cookie_jar,
            timeout=args.timeout,
            user_agent=args.user_agent,
            method=args.method,
            data=args.data,
            data_file=args.data_file,
        )
    except (UrlError, FetchError) as exc:
        print(f"curler: {exc}", file=error)
        return 1

    body = format_body(
        result,
        raw=args.raw,
        pretty=args.pretty,
        color=False if args.no_color else None,
        output=output,
    )

    if args.headers:
        print(result.headers, end="", file=output)
    elif args.include_headers:
        print(result.headers, end="", file=output)
        print(body, end="", file=output)
    else:
        print(body, end="", file=output)

    if args.output is not None:
        text = build_save_text(
            url=result.url,
            headers=result.headers,
            body=result.body,
            include_headers=args.include_headers,
        )
        try:
            Path(args.output).write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"curler: {exc}", file=error)
            return 1
        sty = Stylizer.auto(stream=output, color=False if args.no_color else None)
        print(sty.bold(f"Saved on {args.output}"), file=output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
