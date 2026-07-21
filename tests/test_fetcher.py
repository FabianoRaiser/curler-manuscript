import unittest
from types import SimpleNamespace
from unittest.mock import patch

from curler.fetcher import (
    FetchError,
    _curl_prefix,
    build_curl_command,
    fetch,
    split_headers_and_body,
)


class FetcherTest(unittest.TestCase):
    def test_build_curl_command_follows_redirects_and_captures_headers(self):
        self.assertEqual(
            build_curl_command("https://example.com"),
            _curl_prefix() + [
                "https://example.com",
            ],
        )

    def test_split_headers_and_body_uses_last_header_block(self):
        output = (
            b"HTTP/1.1 301 Moved\r\nLocation: https://example.com/\r\n\r\n"
            b"HTTP/2 200\r\nContent-Type: text/html\r\n\r\n"
            b"<html>ok</html>"
        )

        headers, body = split_headers_and_body(output)

        self.assertEqual(headers, "HTTP/2 200\r\nContent-Type: text/html\r\n\r\n")
        self.assertEqual(body, "<html>ok</html>")

    def test_split_headers_and_body_decodes_latin1_from_content_type(self):
        output = (
            b"HTTP/2 200\r\nContent-Type: text/html; charset=ISO-8859-1\r\n\r\n"
            b"<html>caf\xe9</html>"
        )

        headers, body = split_headers_and_body(output)

        self.assertEqual(
            headers,
            "HTTP/2 200\r\nContent-Type: text/html; charset=ISO-8859-1\r\n\r\n",
        )
        self.assertEqual(body, "<html>café</html>")

    def test_split_headers_and_body_decodes_utf8(self):
        output = (
            b"HTTP/2 200\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
            b"<html>caf\xc3\xa9</html>"
        )

        _headers, body = split_headers_and_body(output)

        self.assertEqual(body, "<html>café</html>")

    def test_split_headers_and_body_falls_back_to_latin1_for_invalid_utf8(self):
        output = b"HTTP/2 200\r\nContent-Type: text/html\r\n\r\n<html>avan\xe7ada</html>"

        headers, body = split_headers_and_body(output)

        self.assertEqual(headers, "HTTP/2 200\r\nContent-Type: text/html\r\n\r\n")
        self.assertEqual(body, "<html>avançada</html>")

    def test_charset_from_html_meta(self):
        output = (
            b"HTTP/2 200\r\nContent-Type: text/html\r\n\r\n"
            b'<html><head><meta charset="ISO-8859-1"></head>Solu\xe7\xf5es</html>'
        )

        _, body = split_headers_and_body(output)

        self.assertEqual(body, '<html><head><meta charset="ISO-8859-1"></head>Soluções</html>')

    def test_fetch_runs_curl_and_returns_result(self):
        calls = []

        def fake_run(command, check, capture_output):
            calls.append(
                {
                    "command": command,
                    "check": check,
                    "capture_output": capture_output,
                }
            )
            return SimpleNamespace(
                returncode=0,
                stdout=b"HTTP/2 200\r\nContent-Type: text/html\r\n\r\n<body>Hello</body>",
                stderr=b"",
            )

        with patch("curler.fetcher.shutil.which", return_value="/usr/bin/curl"):
            with patch("curler.fetcher.subprocess.run", side_effect=fake_run):
                result = fetch("https://example.com")

        self.assertEqual(
            calls,
            [
                {
                    "command": build_curl_command("https://example.com"),
                    "check": False,
                    "capture_output": True,
                }
            ],
        )
        self.assertEqual(
            result.headers, "HTTP/2 200\r\nContent-Type: text/html\r\n\r\n"
        )
        self.assertEqual(result.body, "<body>Hello</body>")

    def test_fetch_raises_when_curl_is_missing(self):
        with patch("curler.fetcher.shutil.which", return_value=None):
            with self.assertRaisesRegex(FetchError, "curl was not found"):
                fetch("https://example.com")

    def test_fetch_raises_when_curl_fails(self):
        completed = SimpleNamespace(
            returncode=6, stdout=b"", stderr=b"Could not resolve host"
        )
        with patch("curler.fetcher.shutil.which", return_value="/usr/bin/curl"):
            with patch("curler.fetcher.subprocess.run", return_value=completed):
                with self.assertRaisesRegex(FetchError, "Could not resolve host"):
                    fetch("https://missing.example")

    def test_fetch_includes_headers(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                headers=["Accept: application/json", "X-Debug: 1"],
            ),
            [
                *_curl_prefix(),
                "-H", "Accept: application/json",
                "-H", "X-Debug: 1",
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_cookie_flags(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                cookie="jar.txt",
                cookie_jar="jar.txt",
            ),
            [
                *_curl_prefix(),
                "-b", "jar.txt",
                "-c", "jar.txt",
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_cookie_flag_alone(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                cookie="SESSION=1234567890",
            ),
            [
                *_curl_prefix(),
                "-b", "SESSION=1234567890",
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_cookie_jar_flag_alone(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                cookie_jar="jar.txt",
            ),
            [
                *_curl_prefix(),
                "-c", "jar.txt",
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_timeout_flag(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                timeout=10,
            ),
            [
                *_curl_prefix(timeout=10),
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_user_agent_flag(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                user_agent="Curler/1.0",
            ),
            [
                *_curl_prefix(user_agent="Curler/1.0"),
                "https://example.com",
            ]
        )
    def test_build_curl_command_includes_timeout_and_user_agent_flags(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com",
                timeout=10,
                user_agent="Curler/1.0",
            ),
            [
                *_curl_prefix(timeout=10, user_agent="Curler/1.0"),
                "https://example.com",
            ]
        )

    def test_build_curl_command_includes_method(self):
        self.assertEqual(
            build_curl_command("https://example.com", method="POST"),
            [*_curl_prefix(), "-X", "POST", "https://example.com"],
        )

    def test_build_curl_command_includes_data(self):
        self.assertEqual(
            build_curl_command("https://example.com", data="a=1"),
            [*_curl_prefix(), "--data", "a=1", "https://example.com"],
        )

    def test_build_curl_command_includes_data_file(self):
        self.assertEqual(
            build_curl_command("https://example.com", data_file="data.txt"),
            [*_curl_prefix(), "--data", "@data.txt", "https://example.com"],
        )

    def test_build_curl_command_includes_method_and_data(self):
        self.assertEqual(
            build_curl_command(
                "https://example.com", 
                method="PUT", 
                data='{"a":1}',
            ),
            [
                *_curl_prefix(),
                "-X",
                "PUT",
                "--data", '{"a":1}',
                "https://example.com",
            ]
        )


if __name__ == "__main__":
    unittest.main()
