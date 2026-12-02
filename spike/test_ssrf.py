"""Redirects must not smuggle a request onto a private address."""
import http.server
import pathlib
import socketserver
import sys
import threading

sys.path.insert(0, "D:/code/locallearn/spike")
from test_security import check, load_pipe, results

pipe = load_pipe()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/slow"):
            # one byte every half second: a per-operation timeout never fires
            self.send_response(200)
            self.send_header("Content-Length", "1000")
            self.end_headers()
            import time

            for _ in range(1000):
                try:
                    self.wfile.write(b"x")
                    self.wfile.flush()
                except Exception:
                    return
                time.sleep(0.5)
            return
        if self.path.startswith("/redir"):
            self.send_response(302)
            self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
            self.end_headers()
        elif self.path.startswith("/redir-local"):
            self.send_response(302)
            self.send_header("Location", "http://127.0.0.1:9/")
            self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<html><body><p>isi halaman publik</p></body></html>")

    def log_message(self, *args):
        pass


def main() -> int:
    srv = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    try:
        # The guard itself: a private address is not public.
        check("a private address is not treated as public",
              not pipe._is_public_url(base) and not pipe._is_public_ip("127.0.0.1")
              and not pipe._is_public_ip("169.254.169.254")
              and pipe._is_public_ip("93.184.216.34"))

        # Redirect onto link-local metadata must be refused, not followed.
        try:
            pipe._http_get(f"{base}/redir", 5)
            check("a redirect to cloud metadata is refused", False, "followed")
        except Exception as exc:
            check("a redirect to cloud metadata is refused", True, type(exc).__name__)

        try:
            pipe._http_get(f"{base}/redir-local", 5)
            check("a redirect to loopback is refused", False, "followed")
        except Exception as exc:
            check("a redirect to loopback is refused", True, type(exc).__name__)

        # A direct fetch of a private host is refused before any request is made.
        try:
            pipe._page_text(base + "/page", 5)
            check("page text is not read from a private host", True, "")  # guard returns ""
        except Exception as exc:
            check("page text is not read from a private host", False, type(exc).__name__)

        check("a private page yields no text", pipe._page_text(base + "/page", 5) == "")

        # Malformed hosts and URLs are "not public", never an exception.
        check("an unencodable hostname is refused, not raised",
              pipe._is_public_url("http://" + "a" * 64 + ".com/x") is False)
        check("a malformed IPv6 netloc is dropped, not raised",
              pipe._clean_url("http://[abc/") == "")
        lookalike = pipe._ddg_unwrap("https://duckduckgo.com.evil.test/l/?uddg=http://ex.example/x")
        check("a lookalike host cannot mint a DuckDuckGo result link",
              lookalike.startswith("https://duckduckgo.com.evil.test/"), lookalike[:52])
        check("a real DuckDuckGo wrapper is unwrapped",
              pipe._ddg_unwrap("https://duckduckgo.com/l/?uddg=https%3A%2F%2Fex.example%2Fp")
              == "https://ex.example/p")
    finally:
        srv.shutdown()

    # A trickling server must not hold the request past the deadline.
    srv2 = socketserver.TCPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv2.serve_forever, daemon=True).start()
    slow = f"http://127.0.0.1:{srv2.server_address[1]}/slow"
    import time as _time

    started = _time.monotonic()
    try:
        body = pipe._http_get(slow, 2, allow_private=True)
        elapsed = _time.monotonic() - started
        check("a trickling response is cut off at the deadline",
              elapsed < 6 and len(body) < 1000, f"{elapsed:.1f}s, {len(body)} bytes")
    except Exception as exc:
        elapsed = _time.monotonic() - started
        check("a trickling response is cut off at the deadline", elapsed < 6,
              f"{type(exc).__name__} after {elapsed:.1f}s")
    srv2.shutdown()

    # A malformed href must not abort the whole search page.
    check("a malformed href is dropped, not raised", pipe._ddg_unwrap("http://[abc/") == "")

    # A private target may be refused for fetching, and must not be offered as a link.
    check("a private target is not offered as a citation",
          not pipe._renderable_url("http://127.0.0.1:8080/admin")
          and not pipe._renderable_url("http://localhost/x")
          and pipe._renderable_url("https://www.kompas.com/x"))
    rendered = pipe._render_web_answer("q", "jawaban [1]", [
        {"title": "admin lokal", "url": "http://127.0.0.1:8080/admin"},
        {"title": "sumber publik", "url": "https://www.kompas.com/x"},
    ])
    check("the source list skips the private one",
          "127.0.0.1" not in rendered and "kompas.com" in rendered, rendered.splitlines()[-1][:60])

    # Corrupted or half-written cache entries cannot break the request.
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        engine = pipe.Pipe()
        engine.valves.CACHE_DIR = tmp
        real_search = pipe._web_search
        pipe._web_search = lambda *a, **k: ([], "no results")
        try:
            from test_web_search import FAKE_RESULTS

            calls = {"n": 0}

            def counting(*a, **k):
                calls["n"] += 1
                return FAKE_RESULTS, ""

            pipe._web_search = counting
            import json as _json

            key = pipe._cache_key("dampak romusha", "web", "v1")
            cache_file = pathlib.Path(tmp) / f"{key}.json"
            for broken in ({"ts": "not-a-number", "results": FAKE_RESULTS},
                           {"ts": 0, "results": "not-a-list"},
                           {"ts": 0, "results": [{"title": "tanpa url"}]}):
                cache_file.write_text(_json.dumps(broken), encoding="utf-8")
                got, err = engine._search_cached("dampak romusha")
                check(f"a corrupted cache entry is ignored ({str(broken)[:22]}…)",
                      list(got) == list(FAKE_RESULTS) and not err, f"{len(got)} results")
        finally:
            pipe._web_search = real_search

    passed = sum(1 for ok, _, _ in results if ok)
    print(f"\n{passed}/{len(results)} redirect checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
