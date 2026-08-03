import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import curler.cli
from curler import __version__
from curler.fetcher import DEFAULT_TIMEOUT, DEFAULT_USER_AGENT, FetchResult

SIMPLE_HTML = "<html><body>Hello</body></html>"
NESTED_HTML = "<html><body>Hello</body></html>"


class CliTest(unittest.TestCase):
    def test_direct_mode_prints_parsed_body(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ):
            output = StringIO()
            code = curler.cli.main(["example.com"], output=output, error=StringIO())

        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue(), "Hello\n")

    def test_raw_mode_prints_html_body(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ):
            output = StringIO()
            code = curler.cli.main(
                ["--raw", "example.com"], output=output, error=StringIO()
            )

        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue(), SIMPLE_HTML)

    def test_headers_mode_prints_headers(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ):
            output = StringIO()
            code = curler.cli.main(
                ["--headers", "example.com"], output=output, error=StringIO()
            )

        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue(), "HTTP/2 200\n\n")

    def test_include_headers_mode_prints_headers_and_body(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ):
            output = StringIO()
            code = curler.cli.main(
                ["--include-headers", "example.com"], output=output, error=StringIO()
            )

        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue(), "HTTP/2 200\n\nHello\n")

    def test_pretty_mode_prints_formatted_body(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=NESTED_HTML,
            ),
        ):
            output = StringIO()
            code = curler.cli.main(
                ["--pretty", "example.com"], output=output, error=StringIO()
            )

        self.assertEqual(code, 0)
        self.assertEqual(
            output.getvalue(),
            "<html>\n  <body>\n    Hello\n  </body>\n</html>\n",
        )

    def test_no_color_disables_ansi_in_parsed_output(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body='<html><body><a href="/x">Link</a></body></html>',
            ),
        ):
            output = StringIO()
            code = curler.cli.main(
                ["--no-color", "example.com"], output=output, error=StringIO()
            )

        self.assertEqual(code, 0)
        self.assertNotIn("\033[", output.getvalue())
        self.assertIn("Link [1]", output.getvalue())

    def test_direct_mode_reports_invalid_url(self):
        error = StringIO()

        code = curler.cli.main(["ftp://example.com"], output=StringIO(), error=error)

        self.assertEqual(code, 1)
        self.assertIn("Only http:// and https:// URLs are supported.", error.getvalue())

    def test_header_flag_is_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            output = StringIO()
            code = curler.cli.main(
                ["-H", "Accept: application/json", "example.com"],
                output=output,
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=["Accept: application/json"],
            cookie=None,
            cookie_jar=None,
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method=None,
            data=None,
            data_file=None,
        )
    
    def test_multiple_header_flags_are_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            output = StringIO()
            code = curler.cli.main(
                [
                    "-H", "Accept: application/json", 
                    "-H", "X-Debug: 1", 
                    "example.com"
                ],
                output=output,
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=["Accept: application/json", "X-Debug: 1"],
            cookie=None,
            cookie_jar=None,
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method=None,
            data=None,
            data_file=None,
        )

    def test_cookie_flags_are_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            code = curler.cli.main(
                [
                    "--cookie", "jar.txt",
                    "--cookie-jar", "jar.txt",
                    "example.com"
                ],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie="jar.txt",
            cookie_jar="jar.txt",
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method=None,
            data=None,
            data_file=None,
        )


    def test_jar_flag_sets_cookie_and_cookie_jar(self):
        with patch("curler.cli.fetch", return_value=FetchResult(
            url="https://example.com",
            headers="HTTP/2 200\n\n",
            body=SIMPLE_HTML,
        )) as mock_fetch:
            code = curler.cli.main(
                ["--jar", "jar.txt", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie="jar.txt",
            cookie_jar="jar.txt",
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method=None,
            data=None,
            data_file=None,
        )


    def test_jar_conflicts_with_cookie_flags(self):
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            with self.assertRaises(SystemExit):
                curler.cli.main(
                    ["--jar", "a.txt", "--cookie", "b.txt", "example.com"],
                    output=StringIO(),
                    error=StringIO(),
                )
        self.assertIn(
            "--jar cannot be used with --cookie or --cookie-jar",
            stderr.getvalue(),
        )


    def test_timeout_and_user_agent_flags_are_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            code = curler.cli.main(
                ["--timeout", "10", "-A", "Curler-CLI/1.0", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie=None,
            cookie_jar=None,
            timeout=10,
            user_agent="Curler-CLI/1.0",
            method=None,
            data=None,
            data_file=None,
        )

    
    def test_timeout_zero_is_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            code = curler.cli.main(
                ["--timeout", "0", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie=None,
            cookie_jar=None,
            timeout=0.0,
            user_agent=f"Curler-CLI/{__version__}",
            method=None,
            data=None,
            data_file=None,
        )


    def test_method_and_data_flags_are_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            code = curler.cli.main(
                ["-X", "POST", "--data", "a=1", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie=None,
            cookie_jar=None,
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method="POST",
            data="a=1",
            data_file=None,
        )


    def test_method_and_data_file_flags_are_passed_to_fetch(self):
        with patch(
            "curler.cli.fetch",
            return_value=FetchResult(
                url="https://example.com",
                headers="HTTP/2 200\n\n",
                body=SIMPLE_HTML,
            ),
        ) as mock_fetch:
            code = curler.cli.main(
                ["-X", "POST", "--data-file", "data.txt", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertEqual(code, 0)
        mock_fetch.assert_called_once_with(
            "https://example.com",
            headers=None,
            cookie=None,
            cookie_jar=None,
            timeout=DEFAULT_TIMEOUT,
            user_agent=DEFAULT_USER_AGENT,
            method="POST",
            data=None,
            data_file="data.txt",
        )

        
    def test_data_and_data_file_cannot_be_used_together(self):
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            with self.assertRaises(SystemExit):
                curler.cli.main(
                ["--data", "a=1", "--data-file", "data.txt", "example.com"],
                output=StringIO(),
                error=StringIO(),
            )

        self.assertIn("--data and --data-file cannot be used together", stderr.getvalue())

    
    def test_get_with_data_prints_warning(self):
        error = StringIO()
        with patch("curler.cli.fetch", return_value=FetchResult(
            url="https://example.com",
            headers="HTTP/2 200\n\n",
            body=SIMPLE_HTML,
        )):
            code = curler.cli.main(
                ["-X", "GET", "--data", "a=1", "example.com"],
                output=StringIO(),
                error=error,
            )

        self.assertEqual(code, 0)
        self.assertIn("warning: GET with a request body", error.getvalue())

    
    def test_output_writes_file_and_still_prints(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "out.txt")
            with patch(
                "curler.cli.fetch",
                return_value=FetchResult(
                    url="https://example.com",
                    headers="HTTP/2 200\nContent-Type: text/html\n\n",
                    body="<html><head><title>Hi</title></head><body><p>Hello</p></body></html>",
                ),
            ):
                output = StringIO()
                code = curler.cli.main(
                    ["-o", path, "example.com"],
                    output=output,
                    error=StringIO(),
                )
            self.assertEqual(code, 0)
            self.assertIn("Hello", output.getvalue())
            self.assertIn(f"Saved on {path}", output.getvalue())
            text = Path(path).read_text(encoding="utf-8")
            self.assertIn("Hi", text)
            self.assertNotIn("<html>", text)


    def test_output_with_include_headers_saves_headers_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "out.txt")
            with patch(
                "curler.cli.fetch",
                return_value=FetchResult(
                    url="https://example.com",
                    headers="HTTP/2 200\nContent-Type: text/html\n\n",
                    body="<html><head><title>Hi</title></head><body><p>Hello</p></body></html>",
                ),
            ):
                output = StringIO()
                code = curler.cli.main(
                    ["-o", path, "--include-headers", "example.com"],
                    output=output,
                    error=StringIO(),
                )
                self.assertEqual(code, 0)
                self.assertIn("Hello", output.getvalue())
                self.assertIn(f"Saved on {path}", output.getvalue())
                text = Path(path).read_text(encoding="utf-8")
                self.assertIn("Hi", text)
                self.assertIn("HTTP/2 200", text)
                self.assertNotIn("<html>", text)
    

    def test_output_without_url_errors(self):
        stderr = StringIO()
        with patch("sys.stderr", stderr):
            with self.assertRaises(SystemExit):
                curler.cli.main(
                    ["-o", "out.txt"],
                    output=StringIO(),
                    error=StringIO(),
                )
        self.assertIn("URL is required when using -o/--output", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
