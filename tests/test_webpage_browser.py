"""The dynamic browser must never bypass the guarded public-network client."""

import io
import asyncio
from types import SimpleNamespace

import pytest

import webpage_browser as browser


def test_browser_fetch_preserves_json_and_uses_bounded_guarded_client(monkeypatch):
    calls = []
    def fetch(request, *, timeout):
        calls.append((request.full_url, request.get_header("Cookie"), timeout))
        response = io.BytesIO(b'{"text":"Loaded dynamically"}')
        response.headers = {"Content-Type": "application/json", "Set-Cookie": "private=value"}
        response.geturl = lambda: request.full_url
        return response
    monkeypatch.setattr(browser, "open_public_http", fetch)
    capture = browser.PublicBrowserResources(timeout_sec=10)

    mime, data, final_url = capture.fetch("https://93.184.216.34/api")

    assert mime == "application/json"
    assert data == b'{"text":"Loaded dynamically"}'
    assert final_url == "https://93.184.216.34/api"
    assert calls[0][:2] == ("https://93.184.216.34/api", None)
    assert 0 < calls[0][2] <= 10
    # Rebuilding the clean document must reuse already captured images/assets.
    assert capture.fetch("https://93.184.216.34/api") == (mime, data, final_url)
    assert len(calls) == 1


def test_snapshot_keeps_original_image_references_when_cached_body_cannot_be_embedded():
    capture = browser.PublicBrowserResources(timeout_sec=10)
    source = "https://example.test/chart.gif"
    html = f'<img src="{source}" srcset="/fallback.gif">'
    for content_type, body, budget in (
        ("image/gif", b"<html>Unavailable</html>", 1024),
        ("image/gif", b"GIF89a", len(html)),
    ):
        capture.cache[source] = (content_type, body, source)
        assert browser._embed_loaded_images(html, [source], capture, available_bytes=budget) == html


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "file:///etc/passwd", "https://u:p@example.org/", "http://169.254.169.254/"])
def test_browser_resources_reject_private_credentials_and_local_urls_before_io(monkeypatch, url):
    monkeypatch.setattr(browser, "open_public_http", lambda *_a, **_kw: pytest.fail("Unsafe request escaped"))
    with pytest.raises(ValueError):
        browser.PublicBrowserResources(timeout_sec=10).fetch(url)


def test_browser_routes_abort_posts_subframes_and_downloads_without_fetching():
    calls = []
    capture = browser.PublicBrowserResources(timeout_sec=10)
    capture.fetch = lambda url: pytest.fail("Forbidden request fetched")
    main = object()
    async def abort():
        calls.append("abort")
    async def exercise(route):
        await capture.route(route, main_frame=main, slots=asyncio.Semaphore(1))
    for resource, method, frame in (("document", "GET", object()), ("fetch", "POST", main), ("media", "GET", main)):
        request = SimpleNamespace(resource_type=resource, method=method, frame=frame, url="https://example.org/")
        route = SimpleNamespace(request=request, abort=abort)
        asyncio.run(exercise(route))
    assert calls == ["abort"] * 3


@pytest.mark.parametrize("resource_type, final_url, embed", [
    ("image", "https://example.test/newer/diagram.gif", True),
    ("image", "https://cdn.example.test/newer/diagram.gif", False),
    ("document", "https://example.test/newer/diagram.gif", False),
], ids=["same-origin-image", "cross-origin-image", "document"])
def test_browser_embeds_same_origin_redirected_images_and_preserves_other_redirects(resource_type, final_url, embed):
    capture = browser.PublicBrowserResources(timeout_sec=10)
    requested = "https://example.test/older/diagram.gif"
    diagram = b"GIF89a"
    capture.fetch = lambda _url: ("image/gif", diagram, final_url)
    main = object()
    fulfilled = []

    async def fulfill(**response):
        fulfilled.append(response)

    async def exercise():
        request = SimpleNamespace(resource_type=resource_type, method="GET", frame=main, url=requested)
        await capture.route(SimpleNamespace(request=request, fulfill=fulfill),
                            main_frame=main, slots=asyncio.Semaphore(1))

    asyncio.run(exercise())
    if embed:
        assert fulfilled == [{"status": 200, "headers": {"content-type": "image/gif"}, "body": diagram}]
    else:
        assert fulfilled == [{"status": 302, "headers": {"location": final_url}}]


def test_browser_limits_pending_image_downloads_on_an_ordinary_site(monkeypatch):
    async def exercise():
        capture = browser.PublicBrowserResources(timeout_sec=10)
        slots = asyncio.Semaphore(8)
        main = object()
        started = asyncio.Event()
        release = asyncio.Event()
        requests = []

        async def broker(_fetch, url):
            requests.append(url)
            if len(requests) == 2:
                started.set()
            await release.wait()
            return "image/png", b"image", url

        async def fulfill(**_response):
            pass

        monkeypatch.setattr(browser.asyncio, "to_thread", broker)
        urls = [f"https://example.test/diagram-{i}.png" for i in range(4)]
        tasks = [asyncio.create_task(capture.route(SimpleNamespace(
            request=SimpleNamespace(resource_type="image", method="GET", frame=main, url=url), fulfill=fulfill,
        ), main_frame=main, slots=slots)) for url in urls]
        await asyncio.wait_for(started.wait(), timeout=2)
        first_batch = requests.copy()
        release.set()
        await asyncio.gather(*tasks)

        assert first_batch == urls[:2]
        assert requests == urls

    asyncio.run(exercise())


def test_browser_capture_enforces_count_byte_and_time_budgets(monkeypatch):
    capture = browser.PublicBrowserResources(timeout_sec=0)
    monkeypatch.setattr(browser, "open_public_http", lambda *_a, **_kw: pytest.fail("Expired capture fetched"))
    with pytest.raises(TimeoutError):
        capture.fetch("https://93.184.216.34/")
    capture = browser.PublicBrowserResources(timeout_sec=10)
    monkeypatch.setattr(browser, "MAX_REQUESTS", 0)
    with pytest.raises(ValueError, match="limit"):
        capture.fetch("https://93.184.216.34/")


def test_browser_resources_reject_oversized_body_and_private_redirect(monkeypatch):
    def response(_request, **_kwargs):
        value = io.BytesIO(b"12345")
        value.headers = {"Content-Type": "text/plain"}
        value.geturl = lambda: "http://127.0.0.1/secret"
        return value
    monkeypatch.setattr(browser, "open_public_http", response)
    monkeypatch.setattr(browser, "MAX_RESOURCE_BYTES", 4)
    capture = browser.PublicBrowserResources(timeout_sec=10)
    with pytest.raises(ValueError):
        capture.fetch("https://93.184.216.34/")
    assert capture.total == 0
    monkeypatch.setattr(browser, "MAX_RESOURCE_BYTES", 10)
    with pytest.raises(ValueError):
        capture.fetch("https://93.184.216.34/")
    assert capture.total == 0


def test_browser_cancel_kills_owned_process_and_removes_temporary_files(tmp_path, monkeypatch):
    import threading
    event = threading.Event()
    event.set()
    calls = []
    monkeypatch.setattr(browser, "browser_runtime", lambda: ("python", "browser"))
    monkeypatch.setattr(browser.tempfile, "tempdir", str(tmp_path))
    process = SimpleNamespace(pid=12345, wait=lambda **_kw: calls.append("wait"), terminate=lambda: calls.append("terminate"))
    monkeypatch.setattr(browser.subprocess, "Popen", lambda *_args, **_kw: process)
    if browser.os.name != "nt":
        monkeypatch.setattr(browser.os, "killpg", lambda pid, _signal: calls.append(pid))
    else:
        monkeypatch.setattr(browser.subprocess, "run", lambda *_args, **_kw: calls.append(12345))
    with pytest.raises(InterruptedError, match="cancelled"):
        browser.render_browser_pdf("https://93.184.216.34/", "", style="website", include_links=False,
                                   links_heading="Links", timeout_sec=1, cancel_event=event)
    assert calls == (["terminate", "wait", "wait"] if browser.os.name != "nt" else [12345, "wait"])
    assert list(tmp_path.iterdir()) == []


def test_dynamic_pdf_worker_can_return_a_snapshot_for_offline_math(monkeypatch):
    options = []
    snapshot = r"<p>\[ \frac14 \]</p>"
    final_url = "https://example.test/final"
    monkeypatch.setattr(browser, "validate_public_http_url", lambda url: url)
    monkeypatch.setattr(browser, "_run_browser_capture", lambda *_a, **kw: (
        options.append(kw["output_kind"]) or f"{final_url}\n{snapshot}".encode()
    ))

    result = browser.render_browser_pdf("https://example.test/original", "", style="website", include_links=False,
                                       links_heading="Links", timeout_sec=2, math_snapshot_fallback=True)

    assert result == (final_url, snapshot)
    assert options == ["pdf_or_html"]


def test_runtime_discovery_rejects_incomplete_or_escaping_installation(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(browser, "_runtime_dir", lambda: tmp_path)
    assert browser.browser_runtime() is None
    (tmp_path / "runtime.json").write_text(json.dumps({"python": "python", "browser": "../../outside"}))
    assert browser.browser_runtime() is None


def test_dynamic_cleanup_snapshot_keeps_hydrated_comments_and_cssom_styles():
    import subprocess
    from textwrap import dedent
    runtime = browser.browser_runtime()
    if runtime is None:
        pytest.skip("Optional browser component is not installed")
    script = dedent('''
        import sys
        sys.path[:0] = [sys.argv[1], 'backend']
        import webpage_browser as browser
        browser.validate_public_http_url = lambda url: url
        html = """<html><head><style id="runtime"></style></head><body>
          <h1>Article</h1><section id="comments"></section>
          <script>
            document.querySelector('#comments').textContent = 'Loaded discussion';
            document.querySelector('#runtime').sheet.insertRule('section { color: rgb(1, 2, 3); }');
          </script></body></html>"""
        browser.PublicBrowserResources.fetch = lambda self, url: ('text/html', html.encode(), url)
        result = browser._capture(dict(url='https://example.test/article', html='', timeout_sec=15,
            style='website', include_links=False, links_heading='', output_kind='html'), sys.argv[2])
        url, captured = result.decode().split('\\n', 1)
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(captured, 'html.parser')
        assert url == 'https://example.test/article'
        assert soup.select_one('#comments').get_text() == 'Loaded discussion'
        assert 'color: rgb(1, 2, 3)' in soup.select_one('#runtime').get_text()
    ''')
    result = subprocess.run([runtime[0], '-c', script, str(browser._runtime_dir() / 'packages'), runtime[1]],
                            capture_output=True, text=True, timeout=25)
    assert result.returncode == 0, result.stdout + result.stderr
